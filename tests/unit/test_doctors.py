from unittest.mock import Mock

import pytest

from clinic.doctors import DoctorService
from clinic.errors import ClinicError
from clinic.repository import Repository


def test_add_doctor_saves_it():
    repo = Mock(spec=Repository)
    repo.add_doctor.return_value = 1
    assert DoctorService(repo).add("Farhana", "Cardiology", "1000") == 1
    repo.add_doctor.assert_called_once_with("Farhana", "Cardiology", 1000.0)


@pytest.mark.parametrize("name, specialization, fee", [
    ("", "Cardiology", 1000), ("Farhana", "", 1000), ("Farhana", "Cardiology", "free"),
    ("Farhana", "Cardiology", 0),
])
def test_invalid_doctor_is_rejected(name, specialization, fee):
    repo = Mock(spec=Repository)
    with pytest.raises(ClinicError):
        DoctorService(repo).add(name, specialization, fee)
    repo.add_doctor.assert_not_called()
