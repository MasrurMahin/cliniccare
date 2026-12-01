"""Module 5: Notifications. Listens to appointment events (Observer)."""

import smtplib
from email.message import EmailMessage


class ConsoleSender:
    """Default sender: prints the message (used for the demo)."""

    def send(self, to, subject, body):
        print(f"[EMAIL to {to}] {subject}: {body}")


class EmailSender:
    """Real email over SMTP (network). Tests pass a mock instead of smtplib.SMTP."""

    def __init__(self, host, port, sender, smtp_class=smtplib.SMTP):
        self.host, self.port, self.sender = host, port, sender
        self.smtp_class = smtp_class

    def send(self, to, subject, body):
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.sender, to, subject
        msg.set_content(body)
        with self.smtp_class(self.host, self.port) as smtp:
            smtp.send_message(msg)


class NotificationService:
    def __init__(self, repo, sender):
        self.repo = repo
        self.sender = sender

    def _notify(self, to, subject, body):
        try:
            self.sender.send(to, subject, body)
            status = "SENT"
        except Exception:  # an email failure must never break a booking
            status = "FAILED"
        self.repo.add_notification(to, subject, body, status)
        return status

    def on_appointment_booked(self, appointment):
        patient = self.repo.get_patient(appointment["patient_id"])
        doctor = self.repo.get_doctor(appointment["doctor_id"])
        return self._notify(
            patient["email"], "Appointment confirmed",
            f"Dear {patient['name']}, your appointment with Dr. {doctor['name']} "
            f"is on {appointment['date']} at {appointment['time']}.")

    def on_appointment_cancelled(self, appointment):
        patient = self.repo.get_patient(appointment["patient_id"])
        return self._notify(
            patient["email"], "Appointment cancelled",
            f"Dear {patient['name']}, your appointment on {appointment['date']} "
            f"at {appointment['time']} has been cancelled.")

    def list(self):
        return self.repo.list_notifications()
