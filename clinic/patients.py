"""Module 1: Patients."""

import re

from .errors import ClinicError


class PatientService:
    def __init__(self, repo):
        self.repo = repo

    def register(self, name, email, phone, age):
        name = (name or "").strip()
        email = (email or "").strip().lower()
        if not name:
            raise ClinicError("Name is required")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email):
            raise ClinicError("Email is not valid")
        if not re.fullmatch(r"01[3-9]\d{8}", phone or ""):
            raise ClinicError("Phone must be an 11-digit mobile number (01XXXXXXXXX)")
        try:
            age = int(age)
        except (TypeError, ValueError):
            raise ClinicError("Age must be a number") from None
        if not 0 <= age <= 120:
            raise ClinicError("Age must be between 0 and 120")
        if self.repo.find_patient_by_email(email):
            raise ClinicError("A patient with this email already exists")
        return self.repo.add_patient(name, email, phone, age)

    def list(self):
        return self.repo.list_patients()
