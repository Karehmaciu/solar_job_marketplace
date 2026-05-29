import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _require_secret_key():
    """Generate a persistent secret key file if SECRET_KEY env var is not set."""
    key = os.environ.get("SECRET_KEY")
    if key and key != "dev-only-change-me":
        return key
    key_file = BASE_DIR / "instance" / ".secret_key"
    key_file.parent.mkdir(parents=True, exist_ok=True)
    if key_file.exists():
        return key_file.read_text().strip()
    generated = secrets.token_hex(32)
    key_file.write_text(generated)
    return generated


class Config:
    SECRET_KEY = _require_secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + str(BASE_DIR / "instance" / "ogeat.sqlite"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", str(BASE_DIR / "private_uploads"))
    LOG_DIR = os.environ.get("LOG_DIR", str(BASE_DIR / "logs"))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    LOG_MAX_BYTES = int(os.environ.get("LOG_MAX_BYTES", 1_048_576))
    LOG_BACKUP_COUNT = int(os.environ.get("LOG_BACKUP_COUNT", 10))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024))
    WTF_CSRF_TIME_LIMIT = None  # No expiry for development
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "1") == "1"
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours
    # Security headers
    PREFERRED_URL_SCHEME = "https"
    # M-Pesa
    MPESA_ENV = os.environ.get("MPESA_ENV", "sandbox")
    MPESA_CONSUMER_KEY = os.environ.get("MPESA_CONSUMER_KEY", "")
    MPESA_CONSUMER_SECRET = os.environ.get("MPESA_CONSUMER_SECRET", "")
    MPESA_SHORTCODE = os.environ.get("MPESA_SHORTCODE", "")
    MPESA_PASSKEY = os.environ.get("MPESA_PASSKEY", "")
    MPESA_CALLBACK_URL = os.environ.get("MPESA_CALLBACK_URL", "")
    # Safaricom IP ranges for callback verification
    MPESA_ALLOWED_IPS = os.environ.get(
        "MPESA_ALLOWED_IPS",
        "196.201.214.0/24,196.201.213.0/24"
    )
    # Email (SMTP)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "1") == "1"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")  # Gmail App Password
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "elecsolar@gmail.com")
    MAIL_SENDER_NAME = "OGEAT - Off Grid Energy Alternative Technologies"
    # Token expiry (seconds)
    EMAIL_VERIFY_TOKEN_EXPIRY = int(os.environ.get("EMAIL_VERIFY_TOKEN_EXPIRY", 86400))  # 24 hours
    PASSWORD_RESET_TOKEN_EXPIRY = int(os.environ.get("PASSWORD_RESET_TOKEN_EXPIRY", 3600))  # 1 hour
    # Base URL for links in emails
    BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8006")
