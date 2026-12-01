"""Builds the app and connects all the modules together.

Run:  flask --app clinic.app seed
      flask --app clinic.app run --debug
"""

import os
from datetime import date

from flask import Flask

from .appointments import AppointmentService
from .billing import BillingService, PaymentFactory
from .db import init_db
from .doctors import DoctorService
from .events import EventBus
from .notifications import ConsoleSender, NotificationService
from .patients import PatientService
from .repository import Repository


def create_app(db_path=None, sender=None, today=date.today):
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY", "dev-only")
    if db_path is None:
        os.makedirs(app.instance_path, exist_ok=True)
        db_path = os.path.join(app.instance_path, "clinic.sqlite")
    init_db(db_path)

    repo = Repository(db_path)
    events = EventBus()
    billing = BillingService(repo, PaymentFactory())
    notifications = NotificationService(repo, sender or ConsoleSender())

    # Observer: who reacts to which event
    events.subscribe("appointment_booked", billing.on_appointment_booked)
    events.subscribe("appointment_booked", notifications.on_appointment_booked)
    events.subscribe("appointment_cancelled", billing.on_appointment_cancelled)
    events.subscribe("appointment_cancelled", notifications.on_appointment_cancelled)

    app.config["SERVICES"] = {
        "repo": repo,
        "patients": PatientService(repo),
        "doctors": DoctorService(repo),
        "appointments": AppointmentService(repo, events, today),
        "billing": billing,
        "notifications": notifications,
    }

    @app.cli.command("seed")
    def seed():
        """Add demo doctors and patients."""
        repo.add_doctor("Farhana Rahman", "Cardiology", 1000)
        repo.add_doctor("Tanvir Hasan", "Dermatology", 800)
        repo.add_patient("Abdul Karim", "karim@example.com", "01711000001", 64)
        repo.add_patient("Sadia Islam", "sadia@example.com", "01811000002", 27)
        print("Demo data added.")

    from .web import web
    app.register_blueprint(web)
    return app
