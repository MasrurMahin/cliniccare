"""Repository against a real SQLite database file."""

from clinic.db import init_db
from clinic.repository import Repository


def make_repo(tmp_path):
    path = str(tmp_path / "test.sqlite")
    init_db(path)
    return Repository(path)


def test_patients_and_doctors_are_saved(tmp_path):
    repo = make_repo(tmp_path)
    patient_id = repo.add_patient("Sadia", "sadia@example.com", "01811000002", 27)
    repo.add_doctor("Farhana", "Cardiology", 1000)
    assert repo.get_patient(patient_id)["name"] == "Sadia"
    assert repo.find_patient_by_email("sadia@example.com")["id"] == patient_id
    assert len(repo.list_patients()) == 1 and len(repo.list_doctors()) == 1


def test_appointment_slot_and_invoice(tmp_path):
    repo = make_repo(tmp_path)
    p = repo.add_patient("Sadia", "sadia@example.com", "01811000002", 27)
    d = repo.add_doctor("Farhana", "Cardiology", 1000)
    a = repo.add_appointment(p, d, "2027-01-11", "10:00", "new")
    assert repo.is_slot_taken(d, "2027-01-11", "10:00")

    repo.set_appointment_status(a, "CANCELLED")
    assert not repo.is_slot_taken(d, "2027-01-11", "10:00")   # cancelled slot is free again
    assert repo.list_appointments()[0]["patient_name"] == "Sadia"

    inv = repo.add_invoice(a, 1000, "standard")
    repo.update_invoice(inv, "PAID", "cash", "CASH-1")
    assert repo.get_invoice_for_appointment(a)["status"] == "PAID"
    assert repo.counts()["revenue"] == 1000
    repo.add_notification("sadia@example.com", "Hi", "Body", "SENT")
    assert repo.list_notifications()[0]["subject"] == "Hi"
    assert len(repo.list_invoices()) == 1
