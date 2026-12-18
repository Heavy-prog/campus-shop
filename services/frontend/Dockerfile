FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ARG APP_VERSION=dev
ENV APP_VERSION=$APP_VERSION
LABEL project=campus-shop
USER 10001
EXPOSE 5000
# One worker keeps the Prometheus counters in a single process.
# Kubernetes balances connections, not requests. Closing each one lets new pods share the load.
CMD ["gunicorn", "--bind=0.0.0.0:5000", "--workers=1", "--threads=8", "--keep-alive=0", "--worker-tmp-dir=/dev/shm", "app:create_app()"]
