from flask import request
from flask_login import current_user

from app.extensions import db
from app.logging_config import log_json
from app.models import AuditLog


def log_action(action, target_type=None, target_id=None, details=None):
    actor_id = current_user.id if current_user.is_authenticated else None
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
        details=details,
    )
    db.session.add(entry)
    log_json(
        "ogeat.audit",
        action,
        actor_id=actor_id,
        target_type=target_type,
        target_id=target_id,
        details=details,
        ip_address=entry.ip_address,
    )
