"""Customers who mostly browse and sometimes order."""
from locust import HttpUser, between, task


class Customer(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(8)
    def browse(self):
        self.client.get("/")

    @task(2)
    def view_orders(self):
        self.client.get("/orders")

    @task(1)
    def buy(self):
        # Product 5 has enough stock for every test run.
        self.client.post("/orders", name="POST /orders", data={
            "customer": "Load Test", "product_id": 5, "quantity": 1})
