"""Frontend service: the web pages customers use."""
import os

import requests
from flask import Flask, jsonify, redirect, render_template, request, url_for

from metrics import init_metrics


def create_app(catalog_url=None, orders_url=None):
    app = Flask(__name__)
    init_metrics(app, "frontend")
    catalog = catalog_url or os.environ["CATALOG_URL"]
    orders = orders_url or os.environ["ORDERS_URL"]
    version = os.environ.get("APP_VERSION", "dev")
    app.jinja_env.filters["money"] = lambda cents: f"${cents / 100:.2f}"
    app.context_processor(lambda: {"version": version})

    @app.errorhandler(requests.RequestException)
    def backend_down(_error):
        return render_template(
            "error.html", message="The shop is busy. Please try again."), 503

    def fetch(url):
        reply = requests.get(url, timeout=5)
        reply.raise_for_status()
        return reply.json()

    @app.get("/healthz")
    def healthz():
        return jsonify(status="ok", version=version)

    @app.get("/")
    def index():
        return render_template("index.html", products=fetch(f"{catalog}/products"))

    @app.get("/orders")
    def order_list():
        return render_template("orders.html", orders=fetch(f"{orders}/orders"))

    @app.get("/orders/<int:order_id>")
    def order_detail(order_id):
        reply = requests.get(f"{orders}/orders/{order_id}", timeout=5)
        if reply.status_code == 404:
            return render_template("error.html", message="Order not found."), 404
        reply.raise_for_status()
        return render_template("order.html", order=reply.json())

    @app.post("/orders")
    def place_order():
        try:
            payload = {"customer": request.form.get("customer", ""),
                       "product_id": int(request.form.get("product_id", "")),
                       "quantity": int(request.form.get("quantity", ""))}
        except ValueError:
            return render_template(
                "error.html", message="Enter a valid quantity."), 400
        reply = requests.post(f"{orders}/orders", json=payload, timeout=10)
        if reply.status_code in (400, 404, 409):
            message = reply.json()["error"].capitalize() + "."
            return render_template("error.html", message=message), reply.status_code
        reply.raise_for_status()
        return redirect(url_for("order_detail", order_id=reply.json()["id"]), 303)

    return app
