"""Catalog service: products and their stock."""
import os

from flask import Flask, jsonify, request
from sqlalchemy import (Column, Integer, MetaData, String, Table, func, insert,
                        select, text, update)

from db import connect
from metrics import init_metrics

metadata = MetaData()
products = Table(
    "products", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(100), nullable=False),
    Column("price_cents", Integer, nullable=False),
    Column("stock", Integer, nullable=False))

SEED = [
    {"id": 1, "name": "Mechanical Keyboard", "price_cents": 7999, "stock": 500},
    {"id": 2, "name": "Wireless Mouse", "price_cents": 2499, "stock": 500},
    {"id": 3, "name": "USB-C Hub", "price_cents": 3999, "stock": 500},
    {"id": 4, "name": "Limited Edition Desk Mat", "price_cents": 1999, "stock": 3},
    {"id": 5, "name": "Sticker Pack", "price_cents": 299, "stock": 1000000},
]


def seed(conn):
    if conn.execute(select(func.count()).select_from(products)).scalar() == 0:
        conn.execute(insert(products), SEED)


def read_quantity():
    body = request.get_json(silent=True)
    quantity = body.get("quantity") if isinstance(body, dict) else None
    if type(quantity) is not int or not 1 <= quantity <= 100:
        return None
    return quantity


def create_app(database_url=None):
    app = Flask(__name__)
    init_metrics(app, "catalog")
    engine = connect(database_url or os.environ["DATABASE_URL"], metadata, seed)

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok")

    @app.get("/readyz")
    def readyz():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return jsonify(status="ready")

    @app.get("/products")
    def list_products():
        with engine.connect() as conn:
            rows = conn.execute(select(products).order_by(products.c.id))
            return jsonify([dict(r._mapping) for r in rows])

    @app.get("/products/<int:product_id>")
    def get_product(product_id):
        with engine.connect() as conn:
            row = conn.execute(select(products).where(
                products.c.id == product_id)).first()
        if row is None:
            return jsonify(error="product not found"), 404
        return jsonify(dict(row._mapping))

    def change_stock(product_id, delta):
        """Apply the change in one statement so parallel orders cannot oversell."""
        with engine.begin() as conn:
            changed = conn.execute(
                update(products)
                .where(products.c.id == product_id, products.c.stock + delta >= 0)
                .values(stock=products.c.stock + delta)).rowcount
            row = conn.execute(select(products).where(
                products.c.id == product_id)).first()
        if row is None:
            return jsonify(error="product not found"), 404
        if not changed:
            return jsonify(error="not enough stock"), 409
        return jsonify(dict(row._mapping))

    @app.post("/products/<int:product_id>/reserve")
    def reserve(product_id):
        quantity = read_quantity()
        if quantity is None:
            return jsonify(error="quantity must be between 1 and 100"), 400
        return change_stock(product_id, -quantity)

    @app.post("/products/<int:product_id>/release")
    def release(product_id):
        quantity = read_quantity()
        if quantity is None:
            return jsonify(error="quantity must be between 1 and 100"), 400
        return change_stock(product_id, quantity)

    return app
