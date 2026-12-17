import pytest
import requests
import responses
from sqlalchemy.exc import SQLAlchemyError

import app as orders_app

CATALOG = "http://catalog.test"
ORDER = {"customer": "Ayesha", "product_id": 2, "quantity": 3}
PRODUCT = {"id": 2, "name": "Wireless Mouse", "price_cents": 2499, "stock": 497}


@pytest.fixture
def client(tmp_path):
    return orders_app.create_app(
        f"sqlite:///{tmp_path}/test.db", CATALOG).test_client()


@responses.activate
def test_order_reserves_stock_and_is_stored(client):
    call = responses.post(f"{CATALOG}/products/2/reserve", json=PRODUCT)
    reply = client.post("/orders", json=ORDER)
    assert reply.status_code == 201
    assert reply.get_json()["total_cents"] == 7497
    assert call.call_count == 1
    order_id = reply.get_json()["id"]
    assert client.get(f"/orders/{order_id}").get_json()["customer"] == "Ayesha"
    assert len(client.get("/orders").get_json()) == 1


@responses.activate
@pytest.mark.parametrize("status", [404, 409])
def test_catalog_refusal_is_passed_on(client, status):
    responses.post(f"{CATALOG}/products/2/reserve", json={"error": "no"}, status=status)
    assert client.post("/orders", json=ORDER).status_code == status
    assert client.get("/orders").get_json() == []


@responses.activate
def test_catalog_down_is_503(client):
    responses.post(f"{CATALOG}/products/2/reserve", body=requests.ConnectionError())
    assert client.post("/orders", json=ORDER).status_code == 503


@responses.activate
def test_stock_is_returned_when_storing_fails(client, monkeypatch):
    responses.post(f"{CATALOG}/products/2/reserve", json=PRODUCT)
    release = responses.post(f"{CATALOG}/products/2/release", json=PRODUCT)

    def broken_insert(_table):
        raise SQLAlchemyError("disk full")
    monkeypatch.setattr(orders_app, "insert", broken_insert)
    assert client.post("/orders", json=ORDER).status_code == 503
    assert release.call_count == 1


@pytest.mark.parametrize("change", [{"customer": " "}, {"customer": None},
                                    {"product_id": "2"}, {"quantity": 0},
                                    {"quantity": 101}])
def test_rejects_bad_orders(client, change):
    assert client.post("/orders", json={**ORDER, **change}).status_code == 400


def test_unknown_order_is_404(client):
    assert client.get("/orders/9").status_code == 404
