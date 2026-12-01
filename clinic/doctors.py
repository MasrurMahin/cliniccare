"""Module 2: Doctors."""

from .errors import ClinicError


class DoctorService:
    def __init__(self, repo):
        self.repo = repo

    def add(self, name, specialization, fee):
        name = (name or "").strip()
        specialization = (specialization or "").strip()
        if not name or not specialization:
            raise ClinicError("Name and specialization are required")
        try:
            fee = float(fee)
        except (TypeError, ValueError):
            raise ClinicError("Fee must be a number") from None
        if fee <= 0:
            raise ClinicError("Fee must be more than 0")
        return self.repo.add_doctor(name, specialization, fee)

    def list(self):
        return self.repo.list_doctors()
