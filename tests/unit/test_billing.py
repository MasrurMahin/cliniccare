from unittest.mock import Mock

import pytest

from clinic.billing import (BillingService, BkashPayment, CardPayment, CashPayment, FollowUpFee,
                            PaymentFactory, SeniorFee, StandardFee, choose_fee_rule)
from clinic.errors import ClinicError
from clinic.repository import Repository

APPOINTMENT = {"id": 5, "patient_id": 1, "doctor_id": 2, "visit_type": "new"}


# ---- Strategy: fee rules ----
def test_fee_rules():
    assert StandardFee().calculate(1000) == 1000
    assert FollowUpFee().calculate(1000) == 500
    assert SeniorFee().calculate(1000) == 700


@pytest.mark.parametrize("visit_type, age, rule", [
    ("new", 30, StandardFee), ("new", 65, SeniorFee), ("follow_up", 65, FollowUpFee),
])
def test_choose_fee_rule(visit_type, age, rule):
    assert isinstance(choose_fee_rule(visit_type, age), rule)


# ---- Factory: payment methods ----
def test_factory_creates_each_method():
    factory = PaymentFactory()
    assert isinstance(factory.create("cash"), CashPayment)
    assert isinstance(factory.create("card"), CardPayment)
    assert isinstance(factory.create("bkash"), BkashPayment)
    with pytest.raises(ClinicError):
        factory.create("bitcoin")


def test_payment_methods_check_details():
    assert CashPayment().pay(500, {}).startswith("CASH-")
    assert CardPayment().pay(500, {"card_number": "4242 4242 4242 4242"}).startswith("CARD-")
    assert BkashPayment().pay(500, {"wallet_number": "01711000001"}).startswith("BK-")
    with pytest.raises(ClinicError):
        CardPayment().pay(500, {"card_number": "123"})
    with pytest.raises(ClinicError):
        BkashPayment().pay(500, {"wallet_number": "123"})


# ---- BillingService (database and payment are mocked) ----
def make_service():
    repo = Mock(spec=Repository)                    # fake database
    repo.get_patient.return_value = {"id": 1, "age": 65}
    repo.get_doctor.return_value = {"id": 2, "fee": 1000.0}
    repo.get_invoice.return_value = {"id": 3, "amount": 700.0, "status": "UNPAID"}
    factory = Mock(spec=PaymentFactory)             # fake payment provider
    factory.create.return_value.pay.return_value = "TXN-1"
    return BillingService(repo, factory), repo, factory


def test_booking_creates_invoice_with_fee_rule():
    service, repo, _ = make_service()
    service.on_appointment_booked(APPOINTMENT)
    repo.add_invoice.assert_called_once_with(5, 700.0, "senior_30")   # patient is 65


def test_pay_uses_factory_and_marks_paid():
    service, repo, factory = make_service()
    assert service.pay(3, "bkash", {"wallet_number": "01711000001"}) == "TXN-1"
    factory.create.assert_called_once_with("bkash")
    repo.update_invoice.assert_called_once_with(3, "PAID", "bkash", "TXN-1")


def test_cannot_pay_twice_or_missing_invoice():
    service, repo, factory = make_service()
    repo.get_invoice.return_value = {"id": 3, "amount": 700.0, "status": "PAID"}
    with pytest.raises(ClinicError):
        service.pay(3, "cash", {})
    repo.get_invoice.return_value = None
    with pytest.raises(ClinicError):
        service.pay(3, "cash", {})
    factory.create.assert_not_called()


def test_declined_payment_leaves_invoice_unpaid():
    service, repo, factory = make_service()
    factory.create.return_value.pay.side_effect = ClinicError("Card number must be 16 digits")
    with pytest.raises(ClinicError):
        service.pay(3, "card", {"card_number": "1"})
    repo.update_invoice.assert_not_called()


@pytest.mark.parametrize("old_status, new_status", [("PAID", "REFUNDED"), ("UNPAID", "VOID")])
def test_cancel_refunds_or_voids_invoice(old_status, new_status):
    service, repo, _ = make_service()
    repo.get_invoice_for_appointment.return_value = {"id": 3, "status": old_status}
    service.on_appointment_cancelled(APPOINTMENT)
    repo.update_invoice.assert_called_once_with(3, new_status)


def test_cancel_without_invoice_does_nothing():
    service, repo, _ = make_service()
    repo.get_invoice_for_appointment.return_value = None
    service.on_appointment_cancelled(APPOINTMENT)
    repo.update_invoice.assert_not_called()
