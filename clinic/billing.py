"""Module 4: Billing and payments.

Strategy pattern: FeeRule classes decide the price.
Factory pattern:  PaymentFactory creates the right payment method.
"""

import re
import uuid

from .errors import ClinicError


# ---------- Strategy: fee rules ----------
class FeeRule:
    name = "base"

    def calculate(self, fee):
        raise NotImplementedError


class StandardFee(FeeRule):
    name = "standard"

    def calculate(self, fee):
        return round(fee, 2)


class FollowUpFee(FeeRule):
    name = "follow_up_50"

    def calculate(self, fee):
        return round(fee * 0.5, 2)


class SeniorFee(FeeRule):
    name = "senior_30"

    def calculate(self, fee):
        return round(fee * 0.7, 2)


def choose_fee_rule(visit_type, age):
    if visit_type == "follow_up":
        return FollowUpFee()
    if age >= 60:
        return SeniorFee()
    return StandardFee()


# ---------- Factory: payment methods ----------
class PaymentMethod:
    def pay(self, amount, details):
        """Take the money and return a transaction id, or raise ClinicError."""
        raise NotImplementedError


class CashPayment(PaymentMethod):
    def pay(self, amount, details):
        return "CASH-" + uuid.uuid4().hex[:8].upper()


class CardPayment(PaymentMethod):
    def pay(self, amount, details):
        number = details.get("card_number", "").replace(" ", "")
        if not re.fullmatch(r"\d{16}", number):
            raise ClinicError("Card number must be 16 digits")
        return "CARD-" + uuid.uuid4().hex[:8].upper()


class BkashPayment(PaymentMethod):
    def pay(self, amount, details):
        wallet = details.get("wallet_number", "")
        if not re.fullmatch(r"01[3-9]\d{8}", wallet):
            raise ClinicError("bKash wallet must be an 11-digit mobile number")
        return "BK-" + uuid.uuid4().hex[:8].upper()


class PaymentFactory:
    def __init__(self):
        self.methods = {"cash": CashPayment, "card": CardPayment, "bkash": BkashPayment}

    def create(self, method):
        if method not in self.methods:
            raise ClinicError(f"Unknown payment method: {method}")
        return self.methods[method]()


# ---------- Billing service ----------
class BillingService:
    def __init__(self, repo, payment_factory):
        self.repo = repo
        self.payment_factory = payment_factory

    # Observer listeners (subscribed in app.py)
    def on_appointment_booked(self, appointment):
        patient = self.repo.get_patient(appointment["patient_id"])
        doctor = self.repo.get_doctor(appointment["doctor_id"])
        rule = choose_fee_rule(appointment["visit_type"], patient["age"])
        return self.repo.add_invoice(appointment["id"], rule.calculate(doctor["fee"]), rule.name)

    def on_appointment_cancelled(self, appointment):
        invoice = self.repo.get_invoice_for_appointment(appointment["id"])
        if invoice:
            new_status = "REFUNDED" if invoice["status"] == "PAID" else "VOID"
            self.repo.update_invoice(invoice["id"], new_status)

    def pay(self, invoice_id, method, details):
        invoice = self.repo.get_invoice(invoice_id)
        if not invoice:
            raise ClinicError("Invoice not found")
        if invoice["status"] != "UNPAID":
            raise ClinicError("This invoice is not payable")
        if method == "nagad":
            transaction_id = "NAGAD-" + str(invoice_id)
            self.repo.update_invoice(invoice_id, "PAID", method, transaction_id)
            return transaction_id
        payment = self.payment_factory.create(method)
        transaction_id = payment.pay(invoice["amount"], details)
        self.repo.update_invoice(invoice_id, "PAID", method, transaction_id)
        return transaction_id

    def list(self):
        return self.repo.list_invoices()
