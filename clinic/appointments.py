"""Module 3: Appointments. Publishes events for other modules (Observer)."""

import re
from datetime import date

from .errors import ClinicError


class AppointmentService:
    def __init__(self, repo, events, today=date.today):
        self.repo = repo
        self.events = events
        self.today = today  # a function, so tests can fix "today"

    def book(self, patient_id, doctor_id, day, time, visit_type="new"):
        if not self.repo.get_patient(patient_id):
            raise ClinicError("Patient not found")
        if not self.repo.get_doctor(doctor_id):
            raise ClinicError("Doctor not found")
        try:
            booking_date = date.fromisoformat(day)
        except (TypeError, ValueError):
            raise ClinicError("Date must be YYYY-MM-DD") from None
        if booking_date < self.today():
            raise ClinicError("Cannot book an appointment in the past")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", time or ""):
            raise ClinicError("Time must be HH:MM")
        if visit_type not in ("new", "follow_up"):
            raise ClinicError("Visit type must be 'new' or 'follow_up'")
        if self.repo.is_slot_taken(doctor_id, day, time):
            raise ClinicError("That slot is already booked")

        appointment_id = self.repo.add_appointment(patient_id, doctor_id, day, time, visit_type)
        appointment = self.repo.get_appointment(appointment_id)
        self.events.publish("appointment_booked", appointment)
        return appointment

    def cancel(self, appointment_id):
        appointment = self.repo.get_appointment(appointment_id)
        if not appointment:
            raise ClinicError("Appointment not found")
        if appointment["status"] != "BOOKED":
            raise ClinicError("Only booked appointments can be cancelled")
        self.repo.set_appointment_status(appointment_id, "CANCELLED")
        appointment["status"] = "CANCELLED"
        self.events.publish("appointment_cancelled", appointment)
        return appointment

    def list(self):
        return self.repo.list_appointments()
