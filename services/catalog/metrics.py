"""Prometheus request metrics shared by every route of the service."""
import time

from flask import Response, g, request
from prometheus_client import (CONTENT_TYPE_LATEST, CollectorRegistry, Counter,
                               Histogram, generate_latest)


def init_metrics(app, service):
    registry = CollectorRegistry()
    requests_total = Counter(
        "http_requests_total", "HTTP requests handled",
        ["service", "method", "route", "status"], registry=registry)
    duration = Histogram(
        "http_request_duration_seconds", "HTTP request duration",
        ["service", "route"], registry=registry)

    @app.before_request
    def start_timer():
        g.started = time.perf_counter()

    @app.after_request
    def record(response):
        # The URL rule, not the raw path, keeps the number of series small.
        route = request.url_rule.rule if request.url_rule else "unmatched"
        if route not in ("/metrics", "/healthz", "/readyz"):
            requests_total.labels(service, request.method, route,
                                  response.status_code).inc()
            duration.labels(service, route).observe(
                time.perf_counter() - g.started)
        return response

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry),
                        content_type=CONTENT_TYPE_LATEST)
