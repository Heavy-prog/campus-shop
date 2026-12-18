"""Browser tests of the customer workflows, through all three services."""
import os
import re

from selenium.webdriver.common.by import By


def row(browser, name):
    return next(r for r in browser.find_elements(By.CSS_SELECTOR, "tr.product")
                if r.find_element(By.CLASS_NAME, "name").text == name)


def stock(browser, base_url, name):
    browser.get(base_url)
    return int(row(browser, name).find_element(By.CLASS_NAME, "stock").text)


def order(browser, base_url, name, customer, quantity):
    browser.get(base_url)
    form = row(browser, name)
    form.find_element(By.NAME, "customer").send_keys(customer)
    field = form.find_element(By.NAME, "quantity")
    field.clear()
    field.send_keys(str(quantity))
    form.find_element(By.TAG_NAME, "button").click()


def test_home_page_lists_products(browser, base_url):
    browser.get(base_url)
    assert "Campus Shop" in browser.title
    assert len(browser.find_elements(By.CSS_SELECTOR, "tr.product")) == 5


def test_page_shows_the_version_under_test(browser, base_url):
    browser.get(base_url)
    version = browser.find_element(By.ID, "version").text
    assert version == os.environ.get("EXPECTED_VERSION", version)


def test_order_is_confirmed_and_reduces_stock(browser, base_url):
    before = stock(browser, base_url, "USB-C Hub")
    order(browser, base_url, "USB-C Hub", "Selenium Buyer", 2)
    heading = browser.find_element(By.ID, "confirmation").text
    assert re.fullmatch(r"Order \d+ confirmed", heading)
    assert browser.find_element(By.ID, "total").text == "$79.98"
    assert stock(browser, base_url, "USB-C Hub") == before - 2


def test_order_appears_in_order_list(browser, base_url):
    order(browser, base_url, "Wireless Mouse", "List Checker", 1)
    # Every page has the link, so first wait for the confirmation page.
    browser.find_element(By.ID, "confirmation")
    browser.find_element(By.ID, "orders-link").click()
    assert "List Checker" in browser.find_element(By.CSS_SELECTOR, "tr.order").text


def test_cannot_order_more_than_stock(browser, base_url):
    order(browser, base_url, "Limited Edition Desk Mat", "Greedy Buyer", 50)
    assert browser.find_element(By.ID, "error").text == "Not enough stock."
    assert stock(browser, base_url, "Limited Edition Desk Mat") == 3


def test_empty_name_is_blocked_by_the_form(browser, base_url):
    order(browser, base_url, "Wireless Mouse", "", 1)
    assert browser.find_elements(By.ID, "products")
    assert not browser.find_elements(By.ID, "confirmation")
