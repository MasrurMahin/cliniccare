"""The whole app (pages + services + real database) through Flask's test client."""

from datetime import date
from unittest.mock import Mock

import pytest

from clinic.app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "test.sqlite"), sender=Mock(), today=lambda: date(2027, 1, 10))
    return app.test_client()


def post(client, url, **data):
    return client.post(url, data=data, follow_redirects=True).get_data(as_text=True)


def setup_patient_and_doctor(client):
    post(client, "/patients", name="Karim", email="karim@example.com", phone="01711000001", age="64")
    post(client, "/doctors", name="Farhana", specialization="Cardiology", fee="1000")


def test_every_page_opens(client):
    for url in ["/", "/patients", "/doctors", "/appointments", "/invoices", "/notifications"]:
        assert client.get(url).status_code == 200


def test_full_flow_book_pay_cancel(client):
    setup_patient_and_doctor(client)
    page = post(client, "/appointments", patient_id="1", doctor_id="1", date="2027-01-11",
                time="10:00", visit_type="new")
    assert "Appointment #1 booked" in page

    assert "700.00" in client.get("/invoices").get_data(as_text=True)   # senior: 30% off
    assert "Invoice #1 paid" in post(client, "/invoices/1/pay", method="bkash",
                                     wallet_number="01711000001")
    assert "700.00" in client.get("/").get_data(as_text=True)          # revenue

    assert "cancelled" in post(client, "/appointments/1/cancel")
    assert "REFUNDED" in client.get("/invoices").get_data(as_text=True)
    assert "Appointment cancelled" in client.get("/notifications").get_data(as_text=True)


def test_errors_are_shown_to_the_user(client):
    setup_patient_and_doctor(client)
    assert "Phone must be" in post(client, "/patients", name="X", email="x@y.com",
                                   phone="123", age="20")
    assert "Fee must be" in post(client, "/doctors", name="X", specialization="Y", fee="free")
    post(client, "/appointments", patient_id="1", doctor_id="1", date="2027-01-11",
         time="10:00", visit_type="new")
    assert "already booked" in post(client, "/appointments", patient_id="1", doctor_id="1",
                                    date="2027-01-11", time="10:00", visit_type="new")
    assert "16 digits" in post(client, "/invoices/1/pay", method="card", card_number="1")
    post(client, "/appointments/1/cancel")
    assert "Only booked" in post(client, "/appointments/1/cancel")


def test_seed_command_adds_demo_data(tmp_path):
    app = create_app(str(tmp_path / "seed.sqlite"))
    result = app.test_cli_runner().invoke(args=["seed"])
    assert "Demo data added" in result.output
    assert len(app.config["SERVICES"]["doctors"].list()) == 2
