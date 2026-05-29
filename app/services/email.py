"""Lightweight email sender using stdlib smtplib — no extra dependencies."""

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from flask import current_app

logger = logging.getLogger("ogeat.app")


def send_email(to_email, subject, html_body, text_body=None):
    """Send an email via SMTP. Returns True on success, False on failure."""
    cfg = current_app.config
    server_host = cfg.get("MAIL_SERVER")
    username = cfg.get("MAIL_USERNAME")
    password = cfg.get("MAIL_PASSWORD")

    if not username or not password:
        logger.warning("MAIL_USERNAME or MAIL_PASSWORD not set — email not sent to %s", to_email)
        return False

    sender_name = cfg.get("MAIL_SENDER_NAME", "OGEAT")
    sender_email = cfg.get("MAIL_DEFAULT_SENDER", username)
    from_header = f"{sender_name} <{sender_email}>"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_header
    msg["To"] = to_email

    if text_body:
        msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(server_host, cfg.get("MAIL_PORT", 587)) as server:
            if cfg.get("MAIL_USE_TLS", True):
                server.starttls()
            server.login(username, password)
            server.sendmail(sender_email, to_email, msg.as_string())
        logger.info("Email sent to %s — subject: %s", to_email, subject)
        return True
    except Exception as exc:
        logger.exception("Failed to send email to %s: %s", to_email, exc)
        return False
