from unittest.mock import Mock

import pytest

from clinic.errors import ClinicError
from clinic.patients import PatientService
from clinic.repository import Repository


def make_service():
    repo = Mock(spec=Repository)          # fake database
    repo.find_patient_by_email.return_value = None
    repo.add_patient.return_value = 1
    return PatientService(repo), repo


def test_register_valid_patient_saves_it():
    service, repo = make_service()
    patient_id = service.register("Sadia Islam", "Sadia@Example.com", "01811000002", "27")
    assert patient_id == 1
    repo.add_patient.assert_called_once_with("Sadia Islam", "sadia@example.com", "01811000002", 27)


@pytest.mark.parametrize("name, email, phone, age", [
    ("", "a@b.com", "01811000002", 27),          # no name
    ("Sadia", "not-an-email", "01811000002", 27),
    ("Sadia", "a@b.com", "12345", 27),             # bad phone
    ("Sadia", "a@b.com", "01811000002", "abc"),    # age not a number
    ("Sadia", "a@b.com", "01811000002", 150),      # age too high
])
def test_invalid_patient_is_rejected(name, email, phone, age):
    service, repo = make_service()
    with pytest.raises(ClinicError):
        service.register(name, email, phone, age)
    repo.add_patient.assert_not_called()


def test_duplicate_email_is_rejected():
    service, repo = make_service()
    repo.find_patient_by_email.return_value = {"id": 9}
    with pytest.raises(ClinicError, match="already exists"):
        service.register("Sadia", "sadia@example.com", "01811000002", 27)
