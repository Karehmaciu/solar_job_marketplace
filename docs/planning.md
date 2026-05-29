# Off Grid Energy Alternative Technologies Planning Pack

## Research and Benchmark Summary

Noble Connections provides a clean two-sided job platform pattern: simple public navigation, role-based registration, searchable job listings, dashboards, an about/how-it-works story, and trust messaging around qualified workers. Off Grid Energy Alternative Technologies adapts that structure for a regulated solar services market, with stricter privacy, EPRA license verification, client vetting, and M-Pesa access control.

Sources used:
- https://nobleconnections.org/about
- https://nobleconnections.org/register
- https://nobleconnections.org/contact

## Product Requirements Document

Off Grid Energy Alternative Technologies connects clients who need solar work with licensed technicians. Clients create accounts, provide approximate location details, complete a solar load sheet, and submit jobs for admin approval. Technicians create accounts, upload EPRA license documents, and remain pending until admins approve them. Admins review licenses, jobs, payments, notes, suspicious accounts, and audit logs.

Key success criteria:
- A client can post a job without exposing exact contact or location publicly.
- A technician cannot access marketplace job details until verified.
- A client cannot search technicians until a KES 200 M-Pesa payment is confirmed server-side.
- Admins can review EPRA documents privately and mark technicians pending, verified, rejected, or suspended.

## Database Schema

- `User`: role, full name, phone, email, password hash, verification flags, suspension flag.
- `ClientProfile`: county, town, area, optional coordinates, vetting and deletion request state.
- `TechnicianProfile`: EPRA number, license class, service areas, skills, experience, verification status, rating.
- `TechnicianLicense`: original filename, private stored filename, content type, upload timestamp.
- `SolarJob`: client, type, county, town, public area, private exact location, budget, urgency, approval status.
- `LoadSheetItem`: appliance, quantity, watts, hours/day, day/night use, AC/DC, starting surge.
- `JobApplication`: job, technician, message, status.
- `Payment`: user, phone, amount, checkout request id, merchant request id, receipt, status, callback JSON.
- `Review`: job, client, technician, rating, comment.
- `Notification`: user, message, read state.
- `AuditLog`: actor, action, target, IP, details.
- `AdminNote`: admin, target type/id, note.

## Security Plan

- Role-based route guards for client, technician, and admin areas.
- Password hashing with Werkzeug.
- CSRF protection through Flask-WTF.
- Login, registration, payment, and upload rate limiting.
- SQLAlchemy ORM queries to avoid SQL injection.
- Private license uploads outside the public static folder.
- Allowed upload types: PDF, JPG, JPEG, PNG.
- Random server filenames for uploaded documents.
- M-Pesa callback is the payment authority; client-side status is ignored.
- Audit logs for login, failed login, technician approval, job approval, payment success/failure, and uploads.
- Secrets read from environment variables only.
- Sensitive data minimization on public and technician-facing pages.

## User Flow Diagram

Client:
Register -> verify contact -> add location -> post job -> add load sheet -> wait for job approval -> pay KES 200 -> search verified technicians -> request/release contact.

Technician:
Register -> upload EPRA license -> pending review -> admin verifies -> browse approved jobs -> apply/message through platform -> receive contact only after release.

Admin:
Login -> review technicians and license documents -> approve/reject/suspend -> review jobs -> view payments -> add notes -> monitor audit logs.

## MVP Feature List

- Public home, how it works, privacy, terms.
- Client registration/login/dashboard.
- Technician registration/login/dashboard.
- EPRA license upload and admin-only viewing.
- Solar job posting and admin approval.
- Load sheet item entry and system sizing estimate.
- Technician job browsing and applications.
- M-Pesa STK Push initiation and callback update.
- Technician search unlocked by successful payment.

## Folder Structure

```text
app/
  templates/
  static/css/
  services/
  utils/
  __init__.py
  models.py
  forms.py
  routes.py
  cli.py
docs/
private_uploads/licenses/
requirements.txt
run.py
.env.example
```

## Test Plan

- Register a client and confirm dashboard access.
- Register a technician with allowed license file type and confirm pending page.
- Try browsing jobs as pending technician and confirm blocked access.
- Create admin, approve technician, and confirm job browsing works.
- Post a client job and confirm it is pending until admin approval.
- Add load sheet appliances and verify Wh, kWh, inverter, battery, and panel estimates.
- Start M-Pesa payment and confirm failed settings do not unlock search.
- Simulate M-Pesa callback and confirm successful payment unlocks technician search.
- Confirm license document URL is admin-only.
- Try uploading an unsupported file type and confirm rejection.

## Future Features

- Real phone/email OTP verification.
- EPRA registry lookup where available.
- Client vetting workflow and site safety checklist.
- In-platform messaging inbox.
- Contact-release approval workflow.
- Dispute handling and job completion workflow.
- Ratings aggregation and fraud detection.
- Object storage with signed admin URLs.
- Background jobs for payment reconciliation.
- Full OWASP ASVS checklist and penetration test.
