"""Orders service: reserves stock in the catalog, then stores the order."""
import os

import requests
from flask import Flask, jsonify, request
from sqlalchemy import (Column, DateTime, Integer, MetaData, String, Table,
                        func, insert, select, text)
from sqlalchemy.exc import SQLAlchemyError

from db import connect
from metrics import init_metrics

metadata = MetaData()
orders = Table(
    "orders", metadata,
    Column("id", Integer, primary_key=True),
    Column("customer", String(80), nullable=False),
    Column("product_id", Integer, nullable=False),
    Column("product_name", String(100), nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("total_cents", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now()))


def to_dict(row):
    data = dict(row._mapping)
    data["created_at"] = data["created_at"].isoformat()
    return data


def create_app(database_url=None, catalog_url=None):
    app = Flask(__name__)
    init_metrics(app, "orders")
    engine = connect(database_url or os.environ["DATABASE_URL"], metadata)
    catalog = catalog_url or os.environ["CATALOG_URL"]

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.get("/readyz")
    def readyz():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return jsonify(status="ready")

    @app.get("/orders")
    def list_orders():
        with engine.connect() as conn:
            rows = conn.execute(
                select(orders).order_by(orders.c.id.desc()).limit(20))
            return jsonify([to_dict(r) for r in rows])

    @app.get("/orders/<int:order_id>")
    def get_order(order_id):
        with engine.connect() as conn:
            row = conn.execute(
                select(orders).where(orders.c.id == order_id)).first()
        if row is None:
            return jsonify(error="order not found"), 404
        return jsonify(to_dict(row))

    @app.post("/orders")
    def create_order():
        body = request.get_json(silent=True)
        body = body if isinstance(body, dict) else {}
        customer = body.get("customer")
        product_id = body.get("product_id")
        quantity = body.get("quantity")
        if not isinstance(customer, str) or not 1 <= len(customer.strip()) <= 80:
            return jsonify(error="customer name is required"), 400
        if type(product_id) is not int:
            return jsonify(error="product_id is required"), 400
        if type(quantity) is not int or not 1 <= quantity <= 100:
            return jsonify(error="quantity must be between 1 and 100"), 400

        item = f"{catalog}/products/{product_id}"
        try:
            reply = requests.post(f"{item}/reserve",
                                  json={"quantity": quantity}, timeout=5)
        except requests.RequestException:
            return jsonify(error="catalog is unavailable"), 503
        if reply.status_code in (404, 409):
            return jsonify(reply.json()), reply.status_code
        if not reply.ok:
            return jsonify(error="catalog is unavailable"), 503

        product = reply.json()
        try:
            with engine.begin() as conn:
                order_id = conn.execute(insert(orders).values(
                    customer=customer.strip(), product_id=product_id,
                    product_name=product["name"], quantity=quantity,
                    total_cents=product["price_cents"] * quantity,
                )).inserted_primary_key[0]
                row = conn.execute(
                    select(orders).where(orders.c.id == order_id)).first()
        except SQLAlchemyError:
            app.logger.exception("order not stored, returning the stock")
            try:
                requests.post(f"{item}/release",
                              json={"quantity": quantity}, timeout=5)
            except requests.RequestException:
                app.logger.exception("stock could not be returned")
            return jsonify(error="order could not be stored"), 503
        return jsonify(to_dict(row)), 201

    return app
