"""Web pages for the reception desk."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from .errors import ClinicError

web = Blueprint("web", __name__)


def service(name):
    return current_app.config["SERVICES"][name]


@web.get("/")
def home():
    return render_template("index.html", counts=service("repo").counts())


@web.route("/patients", methods=["GET", "POST"])
def patients():
    if request.method == "POST":
        f = request.form
        try:
            service("patients").register(f["name"], f["email"], f["phone"], f["age"])
            flash(f"Patient {f['name']} registered", "success")
        except ClinicError as e:
            flash(str(e), "error")
        return redirect(url_for("web.patients"))
    return render_template("patients.html", patients=service("patients").list())


@web.route("/doctors", methods=["GET", "POST"])
def doctors():
    if request.method == "POST":
        f = request.form
        try:
            service("doctors").add(f["name"], f["specialization"], f["fee"])
            flash(f"Dr. {f['name']} added", "success")
        except ClinicError as e:
            flash(str(e), "error")
        return redirect(url_for("web.doctors"))
    return render_template("doctors.html", doctors=service("doctors").list())


@web.route("/appointments", methods=["GET", "POST"])
def appointments():
    if request.method == "POST":
        f = request.form
        try:
            a = service("appointments").book(int(f["patient_id"]), int(f["doctor_id"]),
                                             f["date"], f["time"], f["visit_type"])
            flash(f"Appointment #{a['id']} booked for {a['date']} at {a['time']}", "success")
        except ClinicError as e:
            flash(str(e), "error")
        return redirect(url_for("web.appointments"))
    return render_template("appointments.html",
                           appointments=service("appointments").list(),
                           patients=service("patients").list(),
                           doctors=service("doctors").list())


@web.post("/appointments/<int:appointment_id>/cancel")
def cancel(appointment_id):
    try:
        service("appointments").cancel(appointment_id)
        flash(f"Appointment #{appointment_id} cancelled", "success")
    except ClinicError as e:
        flash(str(e), "error")
    return redirect(url_for("web.appointments"))


@web.get("/invoices")
def invoices():
    billing = service("billing")
    return render_template("invoices.html", invoices=billing.list(),
                           methods=list(billing.payment_factory.methods))


@web.post("/invoices/<int:invoice_id>/pay")
def pay(invoice_id):
    f = request.form
    details = {"card_number": f.get("card_number", ""), "wallet_number": f.get("wallet_number", "")}
    try:
        txn = service("billing").pay(invoice_id, f["method"], details)
        flash(f"Invoice #{invoice_id} paid ({txn})", "success")
    except ClinicError as e:
        flash(str(e), "error")
    return redirect(url_for("web.invoices"))


@web.get("/notifications")
def notifications():
    return render_template("notifications.html", notifications=service("notifications").list())
