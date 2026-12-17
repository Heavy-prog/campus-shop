import pytest
import requests
import responses

from app import create_app

CATALOG, ORDERS = "http://catalog.test", "http://orders.test"
PRODUCT = {"id": 1, "name": "Mouse <b>", "price_cents": 2499, "stock": 7}
ORDER = {"id": 12, "customer": "Ali", "product_name": "Mouse", "quantity": 2,
         "total_cents": 4998}
FORM = {"customer": "Ali", "product_id": "1", "quantity": "2"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("APP_VERSION", "test-7")
    return create_app(CATALOG, ORDERS).test_client()


@responses.activate
def test_home_lists_products_and_version(client):
    responses.get(f"{CATALOG}/products", json=[PRODUCT])
    page = client.get("/").get_data(as_text=True)
    assert "$24.99" in page and "test-7" in page
    assert "Mouse &lt;b&gt;" in page


@responses.activate
def test_order_redirects_to_confirmation(client):
    responses.post(f"{ORDERS}/orders", json=ORDER, status=201)
    responses.get(f"{ORDERS}/orders/12", json=ORDER)
    reply = client.post("/orders", data=FORM, follow_redirects=True)
    assert "Order 12 confirmed" in reply.get_data(as_text=True)


@responses.activate
def test_out_of_stock_message(client):
    responses.post(f"{ORDERS}/orders", json={"error": "not enough stock"}, status=409)
    reply = client.post("/orders", data=FORM)
    assert reply.status_code == 409
    assert "Not enough stock." in reply.get_data(as_text=True)


def test_bad_quantity_is_400(client):
    assert client.post("/orders", data={**FORM, "quantity": "x"}).status_code == 400


@responses.activate
def test_backend_down_shows_503(client):
    responses.get(f"{CATALOG}/products", body=requests.ConnectionError())
    assert client.get("/").status_code == 503
