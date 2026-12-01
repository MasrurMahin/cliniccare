# ClinicCare

![CI](https://github.com/MasrurMahin/cliniccare/actions/workflows/ci.yml/badge.svg)

A small web app for a clinic's reception desk: register patients and doctors, book
appointments, take payments, and notify patients automatically.
Built for **CSE 3206 – Software Engineering Sessional (RUET)**.

## Modules
- Patients
- Doctors
- Appointments
- Billing (fees and payments)
- Notifications

## Design patterns
| Pattern | Type | Where | Why |
|---|---|---|---|
| Factory | Creational | `PaymentFactory` in `clinic/billing.py` | Creates the right payment method (cash, card, bKash) from its name |
| Strategy | Behavioral | `FeeRule` classes in `clinic/billing.py` | Each fee rule (standard, follow-up 50%, senior 30% off) is its own class |
| Observer | Behavioral | `EventBus` in `clinic/events.py` | Booking an appointment automatically creates an invoice and sends a notification |

## Run it
```bash
python -m venv .venv
source .venv/Scripts/activate      # Windows Git Bash  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
flask --app clinic.app seed        # adds demo doctors and patients
flask --app clinic.app run         # open http://127.0.0.1:5000
```
Demo payment details: card `4242 4242 4242 4242`, bKash wallet `01711000001`.

## Test it
```bash
pytest                         # all tests (unit + integration + Selenium)
pytest --cov=clinic            # with coverage summary
pytest tests/unit              # only the fast unit tests (everything external is mocked)
```
GitHub Actions runs all tests on every pull request.

## Project layout
```
clinic/
  patients.py  doctors.py  appointments.py  billing.py  notifications.py   <- the 5 modules
  events.py      Observer (EventBus)
  repository.py  all database code
  app.py         connects everything; web.py has the pages
tests/
  unit/          TDD tests with mocks
  integration/   real database and pages
  e2e/           Selenium browser tests
```

## Git conventions
- Branches: `feature/<module>` for new features, `fix/<what>` for fixes, `test/<what>` for tests only
- Commits: `test(<module>): ...` when adding a failing test, `feat(<module>): ...` for the code that makes it pass
- Every change goes through a pull request; work is tracked on the GitHub Projects board

## Use of AI
An AI assistant (Claude) helped draft parts of this project. All code was run, tested and
committed by me, and I can explain every part.
