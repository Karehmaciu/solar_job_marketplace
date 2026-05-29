# Logging Infrastructure

Off Grid Energy Alternative Technologies uses two complementary logging layers.

## Database Audit Logs

The `AuditLog` table stores durable security and compliance events that admins can inspect from `/admin/audit-logs`.

Covered events include:
- Login and failed login
- Client registration
- Technician EPRA upload
- Technician approval, rejection, or suspension
- Job approval or rejection
- M-Pesa success and failure
- Admin license document access
- Job applications

## Rotating File Logs

Log files are written under `LOG_DIR`, defaulting to `logs/`.

- `application.log`: request lifecycle, job events, load sheet events, application events, server errors.
- `security.log`: login events, authorization denials, private file access, upload validation.
- `payment.log`: STK Push requests, M-Pesa callback receipt, payment success/failure.
- `audit.log`: mirrored audit actions for operational review.

Each line includes timestamp, level, logger name, request ID, user ID when authenticated, remote address, method, path, and event message.

## Privacy Rules

Logs should not contain raw passwords, API credentials, full M-Pesa secrets, or uploaded document contents. Phone and email values are masked where they are useful for debugging.

## Configuration

```text
LOG_DIR=logs
LOG_LEVEL=INFO
LOG_MAX_BYTES=1048576
LOG_BACKUP_COUNT=10
```

For production, ship file logs to a centralized system and configure retention. Keep database audit logs immutable enough for review workflows.
