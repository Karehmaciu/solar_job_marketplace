import json
import logging
import time
import uuid
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import g, has_request_context, render_template, request
from flask_login import current_user
from werkzeug.exceptions import HTTPException


class RequestContextFilter(logging.Filter):
    def filter(self, record):
        record.request_id = getattr(g, "request_id", "-") if has_request_context() else "-"
        record.remote_addr = request.headers.get("X-Forwarded-For", request.remote_addr) if has_request_context() else "-"
        record.method = request.method if has_request_context() else "-"
        record.path = request.path if has_request_context() else "-"
        record.user_id = current_user.id if has_request_context() and current_user.is_authenticated else "-"
        return True


def configure_logging(app):
    log_dir = Path(app.config["LOG_DIR"])
    log_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] request_id=%(request_id)s user_id=%(user_id)s "
        "remote=%(remote_addr)s %(method)s %(path)s - %(message)s"
    )
    context_filter = RequestContextFilter()
    level = getattr(logging, app.config["LOG_LEVEL"].upper(), logging.INFO)

    for logger_name, filename in {
        "ogeat.app": "application.log",
        "ogeat.security": "security.log",
        "ogeat.payment": "payment.log",
        "ogeat.audit": "audit.log",
    }.items():
        logger = logging.getLogger(logger_name)
        logger.setLevel(level)
        logger.propagate = False
        logger.handlers.clear()
        handler = RotatingFileHandler(
            log_dir / filename,
            maxBytes=app.config["LOG_MAX_BYTES"],
            backupCount=app.config["LOG_BACKUP_COUNT"],
            encoding="utf-8",
        )
        handler.setFormatter(formatter)
        handler.addFilter(context_filter)
        logger.addHandler(handler)

    app.logger.handlers.clear()
    app.logger.setLevel(level)
    for handler in logging.getLogger("ogeat.app").handlers:
        app.logger.addHandler(handler)


def register_request_logging(app):
    app_logger = logging.getLogger("ogeat.app")
    security_logger = logging.getLogger("ogeat.security")

    @app.before_request
    def begin_request_log():
        g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        g.request_started_at = time.perf_counter()

    @app.after_request
    def finish_request_log(response):
        elapsed_ms = int((time.perf_counter() - g.get("request_started_at", time.perf_counter())) * 1000)
        request_id = g.get("request_id", str(uuid.uuid4()))
        response.headers["X-Request-ID"] = request_id
        logger = security_logger if response.status_code in {401, 403, 429} else app_logger
        logger.info(
            "request_complete status=%s duration_ms=%s content_length=%s",
            response.status_code,
            elapsed_ms,
            response.calculate_content_length() or 0,
        )
        return response

    @app.errorhandler(Exception)
    def log_unhandled_exception(error):
        if isinstance(error, HTTPException):
            if error.code >= 500:
                app_logger.exception("http_exception status=%s description=%s", error.code, error.description)
            return error
        app_logger.exception("unhandled_exception")
        return render_template("errors.html", title="Something went wrong", message="The error was logged for review."), 500


def log_json(logger_name, event, **fields):
    safe_fields = {key: value for key, value in fields.items() if value is not None}
    logging.getLogger(logger_name).info("%s %s", event, json.dumps(safe_fields, default=str, sort_keys=True))
