"""Browser tests: Selenium drives a real Chrome against the running app.

Run: pytest tests/e2e          (add HEADLESS=0 in front to watch the browser)
"""

import os
import threading
from datetime import date, timedelta

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from werkzeug.serving import make_server

from clinic.app import create_app

TOMORROW = (date.today() + timedelta(days=1)).isoformat()


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    app = create_app(str(tmp_path_factory.mktemp("e2e") / "e2e.sqlite"))
    app.config["SERVICES"]["doctors"].add("Farhana Rahman", "Cardiology", 1000)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(scope="module")
def browser():
    options = webdriver.ChromeOptions()
    if os.environ.get("HEADLESS", "1") != "0":
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    driver_path = os.environ.get("CHROMEDRIVER")   # optional: a specific chromedriver
    driver = webdriver.Chrome(options=options, service=Service(driver_path) if driver_path else None)
    driver.implicitly_wait(3)
    yield driver
    driver.quit()


def message(browser):
    return browser.find_element(By.CLASS_NAME, "flash").text


def book(browser, base_url, time):
    browser.get(base_url + "/appointments")
    browser.execute_script("document.getElementById('date').value = arguments[0]", TOMORROW)
    browser.find_element(By.ID, "time").send_keys(time)
    browser.find_element(By.ID, "book").click()
    return message(browser)


def test_register_patient(browser, base_url):
    browser.get(base_url + "/patients")
    browser.find_element(By.ID, "name").send_keys("Sadia Islam")
    browser.find_element(By.ID, "email").send_keys("sadia@example.com")
    browser.find_element(By.ID, "phone").send_keys("01811000002")
    browser.find_element(By.ID, "age").send_keys("27")
    browser.find_element(By.ID, "save").click()
    assert "Patient Sadia Islam registered" in message(browser)
    assert "sadia@example.com" in browser.find_element(By.ID, "patients-table").text


def test_book_and_pay_with_bkash(browser, base_url):
    assert "booked" in book(browser, base_url, "10:00")
    browser.find_element(By.ID, "nav-invoices").click()
    row = browser.find_element(By.ID, "invoice-1")
    Select(row.find_element(By.CLASS_NAME, "method")).select_by_visible_text("bkash")
    row.find_element(By.NAME, "wallet_number").send_keys("01811000002")
    row.find_element(By.CLASS_NAME, "pay").click()
    assert "Invoice #1 paid" in message(browser)


def test_double_booking_is_blocked(browser, base_url):
    assert "already booked" in book(browser, base_url, "10:00")


def test_cancel_refunds_invoice(browser, base_url):
    browser.get(base_url + "/appointments")
    browser.find_element(By.CSS_SELECTOR, "#appt-1 button").click()
    assert "cancelled" in message(browser)
    browser.find_element(By.ID, "nav-invoices").click()
    assert "REFUNDED" in browser.find_element(By.ID, "invoice-1").text
