import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    return create_app(f"sqlite:///{tmp_path}/test.db").test_client()


def test_lists_seeded_products(client):
    items = client.get("/products").get_json()
    assert len(items) == 5
    assert items[0]["name"] == "Mechanical Keyboard"


def test_unknown_product_is_404(client):
    assert client.get("/products/999").status_code == 404
    assert client.post("/products/999/reserve", json={"quantity": 1}).status_code == 404


def test_reserve_and_release_change_stock(client):
    assert client.post("/products/1/reserve", json={"quantity": 2}).get_json()["stock"] == 498
    assert client.post("/products/1/release", json={"quantity": 2}).get_json()["stock"] == 500


def test_cannot_reserve_more_than_stock(client):
    assert client.post("/products/4/reserve", json={"quantity": 4}).status_code == 409
    assert client.get("/products/4").get_json()["stock"] == 3


@pytest.mark.parametrize("body", [{}, [], {"quantity": 0}, {"quantity": -1},
                                  {"quantity": "2"}, {"quantity": True}])
def test_rejects_bad_quantity(client, body):
    assert client.post("/products/1/reserve", json=body).status_code == 400


def test_restart_keeps_stock(tmp_path):
    url = f"sqlite:///{tmp_path}/keep.db"
    create_app(url).test_client().post("/products/1/reserve", json={"quantity": 5})
    assert create_app(url).test_client().get("/products/1").get_json()["stock"] == 495


def test_health_and_metrics(client):
    assert client.get("/readyz").status_code == 200
    client.get("/products/1")
    text = client.get("/metrics").get_data(as_text=True)
    assert 'route="/products/<int:product_id>"' in text
