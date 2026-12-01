from datetime import date
from unittest.mock import Mock

import pytest

from clinic.appointments import AppointmentService
from clinic.errors import ClinicError
from clinic.events import EventBus
from clinic.repository import Repository

TODAY = date(2027, 1, 10)
APPOINTMENT = {"id": 5, "patient_id": 1, "doctor_id": 2, "date": "2027-01-11",
               "time": "10:00", "visit_type": "new", "status": "BOOKED"}


def make_service():
    repo = Mock(spec=Repository)          # fake database
    repo.get_patient.return_value = {"id": 1}
    repo.get_doctor.return_value = {"id": 2}
    repo.is_slot_taken.return_value = False
    repo.add_appointment.return_value = 5
    repo.get_appointment.return_value = dict(APPOINTMENT)
    events = Mock(spec=EventBus)          # fake event bus
    return AppointmentService(repo, events, today=lambda: TODAY), repo, events


def test_booking_saves_and_publishes_event():
    service, repo, events = make_service()
    appointment = service.book(1, 2, "2027-01-11", "10:00")
    repo.add_appointment.assert_called_once_with(1, 2, "2027-01-11", "10:00", "new")
    events.publish.assert_called_once_with("appointment_booked", appointment)


def test_double_booking_is_rejected():
    service, repo, events = make_service()
    repo.is_slot_taken.return_value = True
    with pytest.raises(ClinicError, match="already booked"):
        service.book(1, 2, "2027-01-11", "10:00")
    events.publish.assert_not_called()


@pytest.mark.parametrize("day, time, visit_type", [
    ("2027-01-09", "10:00", "new"),        # in the past
    ("11/01/2027", "10:00", "new"),        # wrong date format
    ("2027-01-11", "25:00", "new"),        # wrong time
    ("2027-01-11", "10:00", "vip"),        # wrong visit type
])
def test_invalid_booking_is_rejected(day, time, visit_type):
    service, repo, _ = make_service()
    with pytest.raises(ClinicError):
        service.book(1, 2, day, time, visit_type)
    repo.add_appointment.assert_not_called()


def test_unknown_patient_or_doctor_is_rejected():
    service, repo, _ = make_service()
    repo.get_patient.return_value = None
    with pytest.raises(ClinicError, match="Patient"):
        service.book(1, 2, "2027-01-11", "10:00")
    repo.get_patient.return_value = {"id": 1}
    repo.get_doctor.return_value = None
    with pytest.raises(ClinicError, match="Doctor"):
        service.book(1, 2, "2027-01-11", "10:00")


def test_cancel_changes_status_and_publishes_event():
    service, repo, events = make_service()
    appointment = service.cancel(5)
    repo.set_appointment_status.assert_called_once_with(5, "CANCELLED")
    events.publish.assert_called_once_with("appointment_cancelled", appointment)


def test_cannot_cancel_twice_or_missing():
    service, repo, _ = make_service()
    repo.get_appointment.return_value = {**APPOINTMENT, "status": "CANCELLED"}
    with pytest.raises(ClinicError):
        service.cancel(5)
    repo.get_appointment.return_value = None
    with pytest.raises(ClinicError):
        service.cancel(5)
