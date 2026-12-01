"""All database (SQL) code lives here.

Services only talk to this class, so in unit tests we replace it with a mock
and no database is needed.
"""

from .db import connect


class Repository:
    def __init__(self, db_path):
        self.db_path = db_path

    def _one(self, sql, params=()):
        with connect(self.db_path) as conn:
            row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def _all(self, sql, params=()):
        with connect(self.db_path) as conn:
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def _insert(self, sql, params):
        with connect(self.db_path) as conn:
            return conn.execute(sql, params).lastrowid

    def _update(self, sql, params):
        with connect(self.db_path) as conn:
            conn.execute(sql, params)

    # ---- patients ----
    def add_patient(self, name, email, phone, age):
        return self._insert("INSERT INTO patients (name, email, phone, age) VALUES (?, ?, ?, ?)",
                            (name, email, phone, age))

    def get_patient(self, patient_id):
        return self._one("SELECT * FROM patients WHERE id = ?", (patient_id,))

    def find_patient_by_email(self, email):
        return self._one("SELECT * FROM patients WHERE email = ?", (email,))

    def list_patients(self):
        return self._all("SELECT * FROM patients ORDER BY name")

    # ---- doctors ----
    def add_doctor(self, name, specialization, fee):
        return self._insert("INSERT INTO doctors (name, specialization, fee) VALUES (?, ?, ?)",
                            (name, specialization, fee))

    def get_doctor(self, doctor_id):
        return self._one("SELECT * FROM doctors WHERE id = ?", (doctor_id,))

    def list_doctors(self):
        return self._all("SELECT * FROM doctors ORDER BY name")

    # ---- appointments ----
    def add_appointment(self, patient_id, doctor_id, date, time, visit_type):
        return self._insert(
            "INSERT INTO appointments (patient_id, doctor_id, date, time, visit_type) "
            "VALUES (?, ?, ?, ?, ?)", (patient_id, doctor_id, date, time, visit_type))

    def get_appointment(self, appointment_id):
        return self._one("SELECT * FROM appointments WHERE id = ?", (appointment_id,))

    def is_slot_taken(self, doctor_id, date, time):
        row = self._one("SELECT id FROM appointments WHERE doctor_id = ? AND date = ? "
                        "AND time = ? AND status = 'BOOKED'", (doctor_id, date, time))
        return row is not None

    def set_appointment_status(self, appointment_id, status):
        self._update("UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id))

    def list_appointments(self):
        return self._all(
            "SELECT a.*, p.name AS patient_name, d.name AS doctor_name FROM appointments a "
            "JOIN patients p ON p.id = a.patient_id JOIN doctors d ON d.id = a.doctor_id "
            "ORDER BY a.date, a.time")

    # ---- invoices ----
    def add_invoice(self, appointment_id, amount, fee_rule):
        return self._insert("INSERT INTO invoices (appointment_id, amount, fee_rule) VALUES (?, ?, ?)",
                            (appointment_id, amount, fee_rule))

    def get_invoice(self, invoice_id):
        return self._one("SELECT * FROM invoices WHERE id = ?", (invoice_id,))

    def get_invoice_for_appointment(self, appointment_id):
        return self._one("SELECT * FROM invoices WHERE appointment_id = ?", (appointment_id,))

    def update_invoice(self, invoice_id, status, method=None, transaction_id=None):
        self._update("UPDATE invoices SET status = ?, method = COALESCE(?, method), "
                     "transaction_id = COALESCE(?, transaction_id) WHERE id = ?",
                     (status, method, transaction_id, invoice_id))

    def list_invoices(self):
        return self._all("SELECT * FROM invoices ORDER BY id DESC")

    # ---- notifications ----
    def add_notification(self, recipient, subject, message, status):
        return self._insert("INSERT INTO notifications (recipient, subject, message, status) "
                            "VALUES (?, ?, ?, ?)", (recipient, subject, message, status))

    def list_notifications(self):
        return self._all("SELECT * FROM notifications ORDER BY id DESC")

    # ---- dashboard ----
    def counts(self):
        return self._one(
            "SELECT (SELECT COUNT(*) FROM patients) AS patients, "
            "(SELECT COUNT(*) FROM doctors) AS doctors, "
            "(SELECT COUNT(*) FROM appointments WHERE status = 'BOOKED') AS booked, "
            "(SELECT COALESCE(SUM(amount), 0) FROM invoices WHERE status = 'PAID') AS revenue")
