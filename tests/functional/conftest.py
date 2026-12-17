import os
import time
import urllib.request
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")
REPORT_DIR = Path(os.environ.get("REPORT_DIR", "reports/functional"))


@pytest.fixture(scope="session")
def base_url():
    """Wait until the shop and the services behind it answer."""
    deadline = time.time() + 90
    while True:
        try:
            for path in ("/", "/orders"):
                urllib.request.urlopen(BASE_URL + path, timeout=5).close()
            return BASE_URL
        except OSError:
            if time.time() > deadline:
                raise
            time.sleep(2)


@pytest.fixture
def browser(base_url):
    options = webdriver.ChromeOptions()
    for flag in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                 "--window-size=1280,900"):
        options.add_argument(flag)
    if os.environ.get("CHROME_BIN"):
        options.binary_location = os.environ["CHROME_BIN"]
    driver_path = os.environ.get("CHROMEDRIVER")
    driver = webdriver.Chrome(
        options=options, service=Service(driver_path) if driver_path else None)
    driver.implicitly_wait(5)
    yield driver
    driver.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    driver = item.funcargs.get("browser")
    if report.when == "call" and report.failed and driver:
        folder = REPORT_DIR / "screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(folder / f"{item.name}.png"))
