# Off Grid Energy Alternative Technologies

Secure Flask + PostgreSQL MVP for a Kenya solar job marketplace.

## Why Flask + PostgreSQL for this MVP

Flask is the best fit for this first secure MVP because it keeps the backend explicit and easy to review. The platform needs strong server-side authorization, private file handling, CSRF protection, payment callback verification, and admin workflows more than it needs a complex frontend. PostgreSQL gives durable relational constraints for users, jobs, licenses, payments, audit logs, and reviews.

## Setup

1. Create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in PostgreSQL and M-Pesa credentials.

3. Create the database in PostgreSQL, then initialize tables:

```powershell
$env:FLASK_APP="run.py"
flask init-db
flask create-admin
flask run
```

For quick local UI testing without PostgreSQL, leave `DATABASE_URL` unset and the app uses a local SQLite file. Production should use PostgreSQL.

For production rate limiting, configure a durable Flask-Limiter storage backend such as Redis instead of the development in-memory backend.

## Core MVP

- Client registration, dashboard, job posting, and load sheet calculation.
- Technician registration with private EPRA license upload.
- Admin verification for technicians and jobs.
- Approved technicians can browse approved jobs and apply.
- Clients must complete server-confirmed M-Pesa payment before technician search.
- Exact client location, client phone, and license documents are private by default.
- Comprehensive audit and rotating file logging for application, security, payment, and audit events.

## Notes

M-Pesa callback status is the source of truth. The frontend never unlocks paid access by itself.
Logging details are documented in `docs/logging.md`.
