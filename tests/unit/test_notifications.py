from unittest.mock import MagicMock, Mock

from clinic.notifications import ConsoleSender, EmailSender, NotificationService
from clinic.repository import Repository

APPOINTMENT = {"id": 5, "patient_id": 1, "doctor_id": 2, "date": "2027-01-11", "time": "10:00"}


def make_service():
    repo = Mock(spec=Repository)                  # fake database
    repo.get_patient.return_value = {"name": "Sadia", "email": "sadia@example.com"}
    repo.get_doctor.return_value = {"name": "Farhana"}
    sender = Mock()                               # fake email sender (network)
    return NotificationService(repo, sender), repo, sender


def test_booking_sends_confirmation_and_logs_it():
    service, repo, sender = make_service()
    assert service.on_appointment_booked(APPOINTMENT) == "SENT"
    to, subject, body = sender.send.call_args.args
    assert to == "sadia@example.com" and subject == "Appointment confirmed"
    assert "Farhana" in body and "2027-01-11" in body
    repo.add_notification.assert_called_once_with(to, subject, body, "SENT")


def test_email_failure_does_not_crash_and_is_logged_as_failed():
    service, repo, sender = make_service()
    sender.send.side_effect = ConnectionError("mail server down")
    assert service.on_appointment_cancelled(APPOINTMENT) == "FAILED"
    assert repo.add_notification.call_args.args[3] == "FAILED"


def test_email_sender_uses_smtp_without_real_network():
    smtp_class = MagicMock()                      # fake smtplib.SMTP
    EmailSender("smtp.test", 587, "clinic@test", smtp_class).send("a@b.com", "Hi", "Body")
    smtp_class.assert_called_once_with("smtp.test", 587)
    sent = smtp_class.return_value.__enter__.return_value.send_message.call_args.args[0]
    assert sent["To"] == "a@b.com" and sent["Subject"] == "Hi"


def test_console_sender_prints(capsys):
    ConsoleSender().send("a@b.com", "Hi", "Body")
    assert "a@b.com" in capsys.readouterr().out
