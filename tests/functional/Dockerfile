FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir selenium==4.27.1 pytest==8.3.3 pytest-html==4.1.1
ENV CHROME_BIN=/usr/bin/chromium CHROMEDRIVER=/usr/bin/chromedriver REPORT_DIR=/reports PYTHONDONTWRITEBYTECODE=1
LABEL project=campus-shop
WORKDIR /tests
COPY . .
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/functional.xml", "--html=/reports/functional.html", "--self-contained-html"]
