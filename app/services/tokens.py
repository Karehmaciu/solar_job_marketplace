"""Secure token generation and validation using itsdangerous (ships with Flask)."""

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from flask import current_app


def _get_serializer(salt):
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=salt)


# ── Email verification ─────────────────────────────────────────────────────

def generate_email_verify_token(user_id, email):
    """Create a signed token encoding user_id and email."""
    s = _get_serializer("email-verify")
    return s.dumps({"uid": user_id, "email": email})


def validate_email_verify_token(token):
    """Returns dict with uid and email, or None if invalid/expired."""
    s = _get_serializer("email-verify")
    max_age = current_app.config.get("EMAIL_VERIFY_TOKEN_EXPIRY", 86400)
    try:
        data = s.loads(token, max_age=max_age)
        return data
    except (BadSignature, SignatureExpired):
        return None


# ── Password reset ─────────────────────────────────────────────────────────

def generate_password_reset_token(user_id, email):
    """Create a signed token for password reset."""
    s = _get_serializer("password-reset")
    return s.dumps({"uid": user_id, "email": email})


def validate_password_reset_token(token):
    """Returns dict with uid and email, or None if invalid/expired."""
    s = _get_serializer("password-reset")
    max_age = current_app.config.get("PASSWORD_RESET_TOKEN_EXPIRY", 3600)
    try:
        data = s.loads(token, max_age=max_age)
        return data
    except (BadSignature, SignatureExpired):
        return None
