from functools import wraps
from pathlib import Path
from secrets import token_hex

from flask import abort, current_app, flash, redirect, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename

from app.logging_config import log_json

ALLOWED_UPLOADS = {"pdf", "jpg", "jpeg", "png"}


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("main.login"))
            if current_user.is_suspended or current_user.role.value not in roles:
                log_json(
                    "ogeat.security",
                    "authorization_denied",
                    required_roles=roles,
                    user_role=current_user.role.value,
                    user_id=current_user.id,
                    is_suspended=current_user.is_suspended,
                )
                abort(403)
            if current_user.role.value == "technician" and "technician" in roles:
                profile = getattr(current_user, "technician_profile", None)
                if not profile or profile.status.value != "verified":
                    log_json(
                        "ogeat.security",
                        "authorization_pending_review",
                        required_roles=roles,
                        user_role=current_user.role.value,
                        user_id=current_user.id,
                    )
                    flash("Your technician account is awaiting admin approval.", "warning")
                    return redirect(url_for("main.verification_pending"))
            if current_user.role.value == "client" and "client" in roles:
                profile = getattr(current_user, "client_profile", None)
                if not profile or not profile.is_vetted:
                    log_json(
                        "ogeat.security",
                        "authorization_pending_review",
                        required_roles=roles,
                        user_role=current_user.role.value,
                        user_id=current_user.id,
                    )
                    flash("Your client account is awaiting admin approval.", "warning")
                    return redirect(url_for("main.verification_pending"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def save_private_upload(file_storage, subfolder):
    filename = secure_filename(file_storage.filename or "")
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_UPLOADS:
        log_json("ogeat.security", "upload_rejected", original_filename=filename, extension=ext)
        raise ValueError("Only PDF, JPG, JPEG, and PNG files are allowed.")
    stored_filename = f"{token_hex(24)}.{ext}"
    destination = Path(current_app.config["UPLOAD_FOLDER"]) / subfolder
    destination.mkdir(parents=True, exist_ok=True)
    file_storage.save(destination / stored_filename)
    log_json(
        "ogeat.security",
        "upload_saved",
        subfolder=subfolder,
        original_filename=filename,
        stored_filename=stored_filename,
        content_type=file_storage.content_type,
    )
    return filename, stored_filename


def flash_form_errors(form):
    for field_errors in form.errors.values():
        for error in field_errors:
            flash(error, "danger")
