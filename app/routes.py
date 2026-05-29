from pathlib import Path
from types import SimpleNamespace

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .extensions import csrf, db, limiter
from .forms import (
    AdminAdDecisionForm,
    AdminClientDecisionForm,
    AdminCompanyDecisionForm,
    AdminJobDecisionForm,
    AdminTechnicianDecisionForm,
    AdvertisementRequestForm,
    ApplicationForm,
    ClientRegistrationForm,
    CompanyListingForm,
    ContactForm,
    ForgotPasswordForm,
    JobForm,
    LoadItemForm,
    LoginForm,
    PaymentForm,
    ResendVerificationForm,
    ResetPasswordForm,
    ReviewForm,
    SubscriberForm,
    TechnicianRegistrationForm,
)
from .models import (
    AdminNote,
    Advertisement,
    AdvertiserStatus,
    AuditLog,
    CompanyStatus,
    JobApplication,
    JobStatus,
    LoadSheetItem,
    Payment,
    PaymentStatus,
    Review,
    Role,
    SolarCompany,
    SolarJob,
    Subscriber,
    TechnicianLicense,
    TechnicianProfile,
    TechnicianStatus,
    User,
    ClientProfile,
)
import io

from .logging_config import log_json
from .services.audit import log_action
from .services.load_calc import calculate_system
from .services.mpesa import MpesaClient
from .services.email import send_email
from .services.pdf_report import generate_job_report
from .services.tokens import (
    generate_email_verify_token,
    generate_password_reset_token,
    validate_email_verify_token,
    validate_password_reset_token,
)
from .utils.security import flash_form_errors, role_required, save_private_upload

bp = Blueprint("main", __name__)


def mask_contact(value):
    if not value:
        return None
    clean = str(value)
    return f"***{clean[-4:]}" if len(clean) > 4 else "***"


def _send_verification_email(user):
    """Send email verification link. Fails silently if SMTP is not configured."""
    token = generate_email_verify_token(user.id, user.email)
    base_url = current_app.config.get("BASE_URL", "http://127.0.0.1:5000")
    verify_url = f"{base_url}/verify-email?token={token}"
    html = f"""
    <div style="font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:24px;">
      <h2 style="color:#137547;">Off Grid Energy Alternative Technologies</h2>
      <p>Hello {user.full_name},</p>
      <p>Thank you for registering on OGEAT. Please verify your email address by clicking the button below:</p>
      <p style="text-align:center;margin:24px 0;">
        <a href="{verify_url}" style="display:inline-block;background:#137547;color:#fff;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:700;">Verify my email</a>
      </p>
      <p style="color:#666;font-size:0.9rem;">If you did not create this account, please ignore this email. This link expires in 24 hours.</p>
      <p style="color:#666;font-size:0.9rem;">If the button does not work, copy and paste this link into your browser:<br>{verify_url}</p>
      <hr style="border:none;border-top:1px solid #ddd;margin:24px 0;">
      <p style="color:#999;font-size:0.8rem;">OGEAT — Kenya's Solar Technician Marketplace</p>
    </div>
    """
    send_email(user.email, "Verify your OGEAT email address", html)


def _send_password_reset_email(user):
    """Send password reset link."""
    token = generate_password_reset_token(user.id, user.email)
    base_url = current_app.config.get("BASE_URL", "http://127.0.0.1:5000")
    reset_url = f"{base_url}/reset-password?token={token}"
    html = f"""
    <div style="font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:24px;">
      <h2 style="color:#137547;">Off Grid Energy Alternative Technologies</h2>
      <p>Hello {user.full_name},</p>
      <p>We received a request to reset your password. Click the button below to set a new password:</p>
      <p style="text-align:center;margin:24px 0;">
        <a href="{reset_url}" style="display:inline-block;background:#137547;color:#fff;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:700;">Reset my password</a>
      </p>
      <p style="color:#666;font-size:0.9rem;">This link expires in 1 hour. If you did not request this, you can safely ignore this email.</p>
      <p style="color:#666;font-size:0.9rem;">If the button does not work, copy and paste this link:<br>{reset_url}</p>
      <hr style="border:none;border-top:1px solid #ddd;margin:24px 0;">
      <p style="color:#999;font-size:0.8rem;">OGEAT — Kenya's Solar Technician Marketplace</p>
    </div>
    """
    send_email(user.email, "Reset your OGEAT password", html)


@bp.get("/")
def home():
    import datetime
    from app.models import JobStatus
    now = datetime.datetime.now(datetime.timezone.utc)
    open_jobs = SolarJob.query.filter_by(status=JobStatus.APPROVED).count()
    ads = Advertisement.query.filter(
        Advertisement.status == AdvertiserStatus.APPROVED,
        db.or_(Advertisement.expires_at == None, Advertisement.expires_at > now),
    ).order_by(db.func.random()).limit(2).all()
    return render_template("home.html", open_jobs=open_jobs, ads=ads)


@bp.get("/how-it-works")
def how_it_works():
    return render_template("how_it_works.html")


@bp.route("/register/client", methods=["GET", "POST"])
@limiter.limit("8/hour")
def register_client():
    form = ClientRegistrationForm()
    if form.validate_on_submit():
        user = User(role=Role.CLIENT, full_name=form.full_name.data, phone=form.phone.data, email=form.email.data.lower())
        user.set_password(form.password.data)
        profile = ClientProfile(
            user=user,
            county=form.county.data,
            town=form.town.data,
            area=form.area.data,
            latitude=form.latitude.data,
            longitude=form.longitude.data,
        )
        db.session.add_all([user, profile])
        log_action("register_client", "user", None, "Client registered")
        log_json("ogeat.security", "client_registration_success", email=mask_contact(user.email), phone=mask_contact(user.phone))
        db.session.commit()
        login_user(user)
        _send_verification_email(user)
        flash("Account created. Please verify your email and wait for admin approval before accessing client features.", "info")
        return redirect(url_for("main.verification_pending"))
    flash_form_errors(form)
    from app.models import Advertisement, AdvertiserStatus
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc)
    ads = Advertisement.query.filter(
        Advertisement.status == AdvertiserStatus.APPROVED,
        db.or_(Advertisement.expires_at == None, Advertisement.expires_at > now),
    ).order_by(db.func.random()).limit(3).all()
    return render_template("auth/register_client.html", form=form, ads=ads)


@bp.route("/register/technician", methods=["GET", "POST"])
@limiter.limit("5/hour")
def register_technician():
    form = TechnicianRegistrationForm()
    if form.validate_on_submit():
        try:
            original, stored = save_private_upload(form.license_document.data, "licenses")
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("auth/register_technician.html", form=form)
        user = User(role=Role.TECHNICIAN, full_name=form.full_name.data, phone=form.phone.data, email=form.email.data.lower())
        user.set_password(form.password.data)
        profile = TechnicianProfile(
            user=user,
            epra_license_number=form.epra_license_number.data,
            license_class=form.license_class.data,
            service_areas=form.service_areas.data,
            skills=form.skills.data,
            experience=form.experience.data,
        )
        license_record = TechnicianLicense(
            technician=profile,
            original_filename=original,
            stored_filename=stored,
            content_type=form.license_document.data.content_type or "application/octet-stream",
        )
        db.session.add_all([user, profile, license_record])
        log_action("file_upload", "technician_license", None, "License document uploaded")
        log_json(
            "ogeat.security",
            "technician_registration_submitted",
            email=mask_contact(user.email),
            phone=mask_contact(user.phone),
            license_class=profile.license_class,
        )
        db.session.commit()
        login_user(user)
        _send_verification_email(user)
        flash("Account submitted. Please check your email to verify your address.", "info")
        return redirect(url_for("main.verification_pending"))
    flash_form_errors(form)
    return render_template("auth/register_technician.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10/hour")
def login():
    import datetime
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data) and not user.is_suspended:
            login_user(user, remember=form.remember.data)
            log_action("login", "user", user.id)
            log_json("ogeat.security", "login_success", user_id=user.id, role=user.role.value)
            db.session.commit()
            if not user.is_email_verified:
                flash("Your email is not yet verified. Please check your inbox or request a new verification email.", "warning")
            return redirect(url_for("main.route_dashboard"))
        log_action("failed_login", "user", None, form.email.data)
        log_json("ogeat.security", "login_failed", email=mask_contact(form.email.data))
        db.session.commit()
        flash("Invalid credentials or suspended account.", "danger")
    now = datetime.datetime.now(datetime.timezone.utc)
    ads = Advertisement.query.filter(
        Advertisement.status == AdvertiserStatus.APPROVED,
        db.or_(Advertisement.expires_at == None, Advertisement.expires_at > now),
    ).order_by(db.func.random()).limit(2).all()
    return render_template("auth/login.html", form=form, ads=ads)


@bp.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("10/hour")
def admin_login():
    if current_user.is_authenticated:
        if current_user.role == Role.ADMIN:
            return redirect(url_for("main.admin_dashboard"))
        return redirect(url_for("main.route_dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.role == Role.ADMIN and user.check_password(form.password.data) and not user.is_suspended:
            login_user(user, remember=form.remember.data)
            log_action("admin_login", "user", user.id)
            log_json("ogeat.security", "admin_login_success", user_id=user.id)
            db.session.commit()
            return redirect(url_for("main.admin_dashboard"))
        log_action("failed_admin_login", "user", None, form.email.data)
        log_json("ogeat.security", "admin_login_failed", email=mask_contact(form.email.data))
        db.session.commit()
        flash("Admin credentials required or account is suspended.", "danger")
    flash_form_errors(form)
    return render_template("admin/login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    log_json("ogeat.security", "logout", user_id=current_user.id)
    logout_user()
    return redirect(url_for("main.home"))


@bp.get("/dashboard")
@login_required
def route_dashboard():
    if current_user.role == Role.ADMIN:
        return redirect(url_for("main.admin_dashboard"))
    if current_user.role == Role.TECHNICIAN:
        if not current_user.technician_profile or current_user.technician_profile.status != TechnicianStatus.VERIFIED:
            return redirect(url_for("main.verification_pending"))
        return redirect(url_for("main.technician_dashboard"))
    if not current_user.client_profile or not current_user.client_profile.is_vetted:
        return redirect(url_for("main.verification_pending"))
    return redirect(url_for("main.client_dashboard"))


@bp.get("/client/dashboard")
@role_required("client")
def client_dashboard():
    jobs = SolarJob.query.filter_by(client_id=current_user.id).order_by(SolarJob.created_at.desc()).all()
    payments = Payment.query.filter_by(user_id=current_user.id).order_by(Payment.created_at.desc()).all()
    # Build a map: job_id -> list of (application, already_reviewed)
    job_applications = {}
    for job in jobs:
        apps = JobApplication.query.filter_by(job_id=job.id).all()
        app_data = []
        for app in apps:
            reviewed = Review.query.filter_by(
                job_id=job.id, client_id=current_user.id, technician_id=app.technician_id
            ).first() is not None
            app_data.append({"app": app, "reviewed": reviewed})
        job_applications[job.id] = app_data
    return render_template("client/dashboard.html", jobs=jobs, payments=payments, job_applications=job_applications)


@bp.route("/jobs/new", methods=["GET", "POST"])
@role_required("client")
def post_job():
    form = JobForm()
    if form.validate_on_submit():
        job = SolarJob(client_id=current_user.id, **{field: getattr(form, field).data for field in [
            "title", "job_type", "county", "town", "area_public", "exact_location", "budget_kes", "urgency", "description"
        ]})
        db.session.add(job)
        db.session.flush()
        log_action("job_created", "solar_job", job.id)
        log_json("ogeat.app", "job_created", job_id=job.id, client_id=current_user.id, county=job.county, job_type=job.job_type)
        db.session.commit()
        return redirect(url_for("main.load_sheet", job_id=job.id))
    return render_template("client/post_job.html", form=form)


@bp.route("/jobs/<int:job_id>/load-sheet", methods=["GET", "POST"])
@role_required("client")
def load_sheet(job_id):
    job = SolarJob.query.filter_by(id=job_id, client_id=current_user.id).first_or_404()
    form = LoadItemForm()
    if form.validate_on_submit():
        item = LoadSheetItem(
            job=job,
            appliance_name=form.appliance_name.data,
            quantity=form.quantity.data,
            watts=form.watts.data,
            hours_per_day=form.hours_per_day.data,
            use_period=form.use_period.data,
            load_type=form.load_type.data,
            starting_surge_watts=form.starting_surge_watts.data,
        )
        db.session.add(item)
        log_json("ogeat.app", "load_sheet_item_added", job_id=job.id, client_id=current_user.id, watts=item.watts, quantity=item.quantity)
        db.session.commit()
        return redirect(url_for("main.load_sheet", job_id=job.id))
    estimate = calculate_system(job.load_items)
    return render_template("client/load_sheet.html", form=form, job=job, estimate=estimate)


@bp.get("/technician/dashboard")
@role_required("technician")
def technician_dashboard():
    applications = JobApplication.query.filter_by(technician_id=current_user.id).order_by(JobApplication.created_at.desc()).all()
    reviews = Review.query.filter_by(technician_id=current_user.id).order_by(Review.created_at.desc()).all()
    return render_template("technician/dashboard.html", applications=applications, reviews=reviews)


@bp.get("/verification-pending")
@login_required
def verification_pending():
    return render_template("verification_pending.html")


@bp.route("/jobs", methods=["GET"])
@login_required
def browse_jobs():
    if current_user.role == Role.TECHNICIAN and current_user.technician_profile.status != TechnicianStatus.VERIFIED:
        return redirect(url_for("main.verification_pending"))
    query = SolarJob.query.filter_by(status=JobStatus.APPROVED)
    for field in ["county", "job_type", "urgency"]:
        value = request.args.get(field)
        if value:
            query = query.filter(getattr(SolarJob, field) == value)
    jobs = query.order_by(SolarJob.created_at.desc()).all()
    from app.models import Advertisement, AdvertiserStatus
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc)
    ads = Advertisement.query.filter(
        Advertisement.status == AdvertiserStatus.APPROVED,
        db.or_(Advertisement.expires_at == None, Advertisement.expires_at > now),
    ).order_by(db.func.random()).limit(2).all()
    return render_template("technician/browse_jobs.html", jobs=jobs, ads=ads)


@bp.route("/jobs/<int:job_id>/apply", methods=["GET", "POST"])
@role_required("technician")
def apply_job(job_id):
    if current_user.technician_profile.status != TechnicianStatus.VERIFIED:
        return redirect(url_for("main.verification_pending"))
    job = SolarJob.query.filter_by(id=job_id, status=JobStatus.APPROVED).first_or_404()
    form = ApplicationForm()
    if form.validate_on_submit():
        application = JobApplication(job=job, technician_id=current_user.id, message=form.message.data)
        db.session.add(application)
        log_action("job_application", "solar_job", job.id)
        log_json("ogeat.app", "job_application_submitted", job_id=job.id, technician_id=current_user.id)
        db.session.commit()
        flash("Application sent through Off Grid Energy Alternative Technologies.", "success")
        return redirect(url_for("main.technician_dashboard"))
    return render_template("technician/apply.html", job=job, form=form)


@bp.route("/technicians/search")
@role_required("client")
def technician_search():
    # Payment disabled — access is currently free
    technicians = TechnicianProfile.query.filter_by(status=TechnicianStatus.VERIFIED).all()
    return render_template("client/technician_search.html", technicians=technicians)


@bp.route("/payment", methods=["GET", "POST"])
@role_required("client")
@limiter.limit("6/hour")
def payment():
    form = PaymentForm(phone_number=current_user.phone)
    if form.validate_on_submit():
        payment_record = Payment(user_id=current_user.id, phone_number=form.phone_number.data, amount=200)
        db.session.add(payment_record)
        db.session.flush()
        log_json("ogeat.payment", "stk_push_requested", payment_id=payment_record.id, user_id=current_user.id, amount=200, phone=mask_contact(form.phone_number.data))
        try:
            response = MpesaClient().stk_push(form.phone_number.data, 200, f"SC-{payment_record.id}")
            payment_record.checkout_request_id = response.get("CheckoutRequestID")
            payment_record.merchant_request_id = response.get("MerchantRequestID")
        except Exception as exc:
            payment_record.status = PaymentStatus.FAILED
            log_action("payment_failure", "payment", payment_record.id, str(exc))
            log_json("ogeat.payment", "stk_push_failed", payment_id=payment_record.id, user_id=current_user.id, error=str(exc))
            flash("Payment request could not be started. Check M-Pesa settings.", "danger")
        else:
            log_json(
                "ogeat.payment",
                "stk_push_started",
                payment_id=payment_record.id,
                checkout_request_id=payment_record.checkout_request_id,
                merchant_request_id=payment_record.merchant_request_id,
            )
            flash("STK Push sent. Access unlocks after M-Pesa confirms payment.", "info")
        db.session.commit()
        return redirect(url_for("main.client_dashboard"))
    return render_template("client/payment.html", form=form)


@bp.post("/payments/mpesa/callback")
@csrf.exempt
def mpesa_callback():
    # ── IP whitelist enforcement ──────────────────────────────────────
    from ipaddress import ip_address, ip_network
    caller_ip = request.headers.get("X-Forwarded-For", request.remote_addr) or ""
    caller_ip = caller_ip.split(",")[0].strip()
    allowed_raw = current_app.config.get("MPESA_ALLOWED_IPS", "")
    if allowed_raw:
        allowed_nets = [ip_network(n.strip(), strict=False) for n in allowed_raw.split(",") if n.strip()]
        try:
            caller = ip_address(caller_ip)
        except ValueError:
            caller = None
        if caller and not any(caller in net for net in allowed_nets):
            log_json("ogeat.security", "mpesa_callback_ip_rejected", ip=caller_ip)
            abort(403)
    # ── End IP whitelist ──────────────────────────────────────────────

    payload = request.get_json(silent=True) or {}
    stk = payload.get("Body", {}).get("stkCallback", {})
    checkout_id = stk.get("CheckoutRequestID")
    log_json("ogeat.payment", "mpesa_callback_received", checkout_request_id=checkout_id, result_code=stk.get("ResultCode"))
    if not checkout_id:
        log_json("ogeat.payment", "mpesa_callback_rejected", reason="missing_checkout_request_id")
        abort(400)
    payment_record = Payment.query.filter_by(checkout_request_id=checkout_id).first_or_404()
    result_code = stk.get("ResultCode")
    payment_record.raw_callback = payload
    if result_code == 0:
        payment_record.status = PaymentStatus.SUCCESS
        for item in stk.get("CallbackMetadata", {}).get("Item", []):
            if item.get("Name") == "MpesaReceiptNumber":
                payment_record.mpesa_receipt_number = item.get("Value")
        log_action("payment_success", "payment", payment_record.id)
        log_json("ogeat.payment", "payment_success", payment_id=payment_record.id, receipt=payment_record.mpesa_receipt_number)
    else:
        payment_record.status = PaymentStatus.FAILED
        log_action("payment_failure", "payment", payment_record.id, str(stk.get("ResultDesc")))
        log_json("ogeat.payment", "payment_failure", payment_id=payment_record.id, result_desc=stk.get("ResultDesc"))
    db.session.commit()
    return {"ok": True}


@bp.get("/payment/success")
@role_required("client")
def payment_success():
    return render_template("client/payment_success.html")


@bp.get("/admin")
@role_required("admin")
def admin_dashboard():
    technicians = TechnicianProfile.query.order_by(TechnicianProfile.id.desc()).all()
    jobs = SolarJob.query.order_by(SolarJob.created_at.desc()).all()
    clients = User.query.filter_by(role=Role.CLIENT).all()
    ads = Advertisement.query.order_by(Advertisement.created_at.desc()).all()
    companies = SolarCompany.query.order_by(SolarCompany.created_at.desc()).all()
    payments = Payment.query.order_by(Payment.created_at.desc()).limit(20).all()
    return render_template(
        "admin/dashboard.html",
        technicians=technicians,
        jobs=jobs,
        clients=clients,
        ads=ads,
        companies=companies,
        payments=payments,
    )


@bp.route("/admin/clients/<int:user_id>", methods=["GET", "POST"])
@role_required("admin")
def admin_client(user_id):
    client = User.query.filter_by(id=user_id, role=Role.CLIENT).first_or_404()
    profile = client.client_profile
    if not profile:
        abort(404)
    current_status = "suspended" if client.is_suspended else "approved" if profile.is_vetted else "pending"
    form = AdminClientDecisionForm(status=current_status)
    if form.validate_on_submit():
        if form.status.data == "approved":
            profile.is_vetted = True
            client.is_suspended = False
        elif form.status.data == "suspended":
            profile.is_vetted = False
            client.is_suspended = True
        else:
            profile.is_vetted = False
            client.is_suspended = False
        if form.note.data:
            db.session.add(AdminNote(admin_id=current_user.id, target_type="client", target_id=client.id, note=form.note.data))
        log_action("client_approval", "client", client.id, form.status.data)
        log_json("ogeat.security", "client_status_changed", admin_id=current_user.id, client_id=client.id, status=form.status.data)
        db.session.commit()
        return redirect(url_for("main.admin_dashboard"))
    return render_template("admin/client.html", client=client, profile=profile, form=form, current_status=current_status)


@bp.route("/admin/technicians/<int:profile_id>", methods=["GET", "POST"])
@role_required("admin")
def admin_technician(profile_id):
    profile = TechnicianProfile.query.get_or_404(profile_id)
    form = AdminTechnicianDecisionForm(status=profile.status.value)
    if form.validate_on_submit():
        profile.status = TechnicianStatus(form.status.data)
        if form.note.data:
            db.session.add(AdminNote(admin_id=current_user.id, target_type="technician", target_id=profile.id, note=form.note.data))
        log_action("technician_approval", "technician", profile.id, profile.status.value)
        log_json("ogeat.security", "technician_status_changed", admin_id=current_user.id, technician_id=profile.id, status=profile.status.value)
        db.session.commit()
        return redirect(url_for("main.admin_dashboard"))
    return render_template("admin/technician.html", profile=profile, form=form)


@bp.route("/admin/jobs/<int:job_id>", methods=["GET", "POST"])
@role_required("admin")
def admin_job(job_id):
    job = SolarJob.query.get_or_404(job_id)
    form = AdminJobDecisionForm(status=job.status.value)
    if form.validate_on_submit():
        job.status = JobStatus(form.status.data)
        if form.note.data:
            db.session.add(AdminNote(admin_id=current_user.id, target_type="job", target_id=job.id, note=form.note.data))
        log_action("job_approval", "solar_job", job.id, job.status.value)
        log_json("ogeat.app", "job_status_changed", admin_id=current_user.id, job_id=job.id, status=job.status.value)
        db.session.commit()
        return redirect(url_for("main.admin_dashboard"))
    return render_template("admin/job.html", job=job, form=form)


@bp.get("/jobs/<int:job_id>/report.pdf")
@login_required
def job_report_pdf(job_id):
    if current_user.role == Role.CLIENT:
        job = SolarJob.query.filter_by(id=job_id, client_id=current_user.id).first_or_404()
    elif current_user.role == Role.ADMIN:
        job = SolarJob.query.get_or_404(job_id)
    else:
        abort(403)

    estimate = calculate_system(job.load_items)
    pdf_bytes = generate_job_report(job, estimate)

    # Persist a copy to private storage
    reports_dir = Path(current_app.config["UPLOAD_FOLDER"]) / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / f"job_{job_id}_report.pdf").write_bytes(pdf_bytes)

    log_action("job_report_downloaded", "solar_job", job_id)
    log_json("ogeat.app", "job_report_downloaded", job_id=job_id, user_id=current_user.id)
    db.session.commit()

    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"ogeat_job_{job_id}_report.pdf",
    )


@bp.get("/admin/licenses/<int:license_id>")
@role_required("admin")
def view_license(license_id):
    license_record = TechnicianLicense.query.get_or_404(license_id)
    path = Path(current_app.config["UPLOAD_FOLDER"]) / "licenses" / license_record.stored_filename
    if not path.exists():
        abort(404)
    log_action("license_document_viewed", "technician_license", license_record.id)
    log_json("ogeat.security", "license_document_viewed", admin_id=current_user.id, license_id=license_record.id)
    db.session.commit()
    return send_file(path, mimetype=license_record.content_type, download_name=license_record.original_filename)


@bp.get("/admin/audit-logs")
@role_required("admin")
def admin_audit_logs():
    page = request.args.get("page", 1, type=int)
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).paginate(page=page, per_page=50, error_out=False)
    return render_template("admin/audit_logs.html", logs=logs)


@bp.get("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.get("/terms")
def terms():
    return render_template("terms.html")


@bp.get("/cookie-policy")
def cookie_policy():
    return render_template("cookie_policy.html")


@bp.get("/about")
def about():
    return render_template("about.html")


# ── Blog ───────────────────────────────────────────────────────────────────

_BLOG_POSTS = {
    "rise-of-off-grid-solar-developing-communities": {
        "title": "Why off-grid solar keeps gaining ground in underserved communities",
        "category": "Off-grid",
        "read_time": 6,
        "date": "May 2026",
        "excerpt": "Adapted from the LinkedIn post 'The Rise of Off-Grid Solar in Developing Countries,' this article explains why community-led adoption keeps accelerating.",
        "image": "images/blog-offgrid-growth.svg",
        "image_alt": "Illustration of an off-grid community with homes connected by clean solar power",
        "featured": True,
        "sort_order": 1,
        "content": """
            <p>Off-grid solar is no longer a fringe solution reserved for remote households with no alternatives. Across developing regions, it has become one of the fastest and most practical ways to expand energy access, support local enterprise, and reduce dependence on expensive fuel.</p>
            <p>This article is adapted from the LinkedIn post <strong>'The Rise of Off-Grid Solar in Developing Countries.'</strong> The core idea still holds: people do not adopt solar because it is fashionable. They adopt it because it solves immediate problems in daily life.</p>
            <h2>Why demand keeps growing</h2>
            <p>Grid extension remains slow or unreliable in many areas. Families, schools, farms, clinics, and small businesses need dependable power now, not years from now. Solar offers a modular path forward: systems can start small and expand as income and energy demand grow.</p>
            <h2>Solar works because the value is visible</h2>
            <p>When a household can light rooms after sunset, charge phones without travel, or run a small appliance consistently, the benefit is immediate and easy to understand. That direct experience builds trust far faster than abstract marketing language.</p>
            <h2>Community adoption is rarely individual</h2>
            <p>One successful system often influences an entire neighborhood. People ask who installed it, how much it cost, how the owner pays for it, and whether maintenance is available nearby. Word of mouth remains one of the strongest growth channels in off-grid energy.</p>
            <h2>What this means for OGEAT</h2>
            <p>Market growth depends on access to trusted technicians and clearer project matching. OGEAT supports that by helping clients post jobs, compare verified technicians, and move from interest to a real installation workflow.</p>
        """,
    },
    "clean-energy-access-community-outcomes": {
        "title": "Clean energy access changes more than electricity supply",
        "category": "Community Impact",
        "read_time": 5,
        "date": "May 2026",
        "excerpt": "Adapted from 'The Vital Role of Clean Energy Access,' this post reframes solar as a driver of education, safety, productivity, and local resilience.",
        "image": "images/solar-woman.png",
        "image_alt": "Woman standing near a solar installation",
        "featured": False,
        "sort_order": 2,
        "content": """
            <p>Clean energy access is often discussed in technical terms: kilowatts, panels, batteries, and tariffs. But its real impact is social. Reliable power changes how people learn, work, communicate, and plan for the future.</p>
            <p>This post is adapted from the LinkedIn piece <strong>'The Vital Role of Clean Energy Access.'</strong> Its main message is simple: energy access is not just an infrastructure milestone. It is a quality-of-life multiplier.</p>
            <h2>Education improves when the day does not end at sunset</h2>
            <p>Lighting extends study hours, makes adult learning easier, and reduces the dependence on unsafe or expensive fuels. In places where schools or homes struggle with evening visibility, basic solar lighting can make a measurable difference.</p>
            <h2>Health and safety also improve</h2>
            <p>Clean lighting reduces indoor air pollution associated with kerosene and lowers fire risk. Households also benefit from better outdoor security and more confidence moving through daily routines after dark.</p>
            <h2>Productivity rises with reliable power</h2>
            <p>Phone charging, refrigeration, internet access, and small machinery all contribute to income generation. For many small businesses, reliable solar is the difference between limited operating hours and a functioning enterprise.</p>
            <h2>Access matters most when it is maintainable</h2>
            <p>Equipment alone is not enough. Communities need trained installers, transparent advice, and dependable after-sales support. That is why technician visibility and accountability are central to long-term adoption.</p>
        """,
    },
    "solar-does-more-than-lights-off-grid": {
        "title": "In off-grid communities, solar powers much more than light",
        "category": "Off-grid",
        "read_time": 4,
        "date": "May 2026",
        "excerpt": "Adapted from 'Solar Energy: Powering More Than Just Lights in Off-Grid Communities,' this article focuses on communication, mobility, and daily convenience.",
        "image": "images/solar-concept.png",
        "image_alt": "Illustration of a compact solar setup for everyday use",
        "featured": False,
        "sort_order": 3,
        "content": """
            <p>One of the most common mistakes in solar marketing is reducing the technology to a lighting story. Lighting matters, but in many off-grid settings the bigger transformation comes from what solar unlocks around communication, coordination, and daily reliability.</p>
            <p>This article builds on the LinkedIn post <strong>'Solar Energy: Powering More Than Just Lights in Off-Grid Communities.'</strong></p>
            <h2>Phone charging is economic infrastructure</h2>
            <p>A charged phone supports mobile money, customer communication, school coordination, transport planning, and emergency contact. In many households, the ability to charge devices locally is as valuable as lighting itself.</p>
            <h2>Portable power changes daily movement</h2>
            <p>When families no longer need to travel to trading centers just to charge devices or buy fuel, they save both time and money. That convenience compounds over months.</p>
            <h2>Small systems can create larger confidence</h2>
            <p>A lantern, a phone charger, or a basic home system often becomes the first step toward wider solar adoption. Once people see dependable performance, they become more open to larger systems for shops, farms, clinics, or schools.</p>
            <h2>The marketplace gap is trust</h2>
            <p>People need to know who can size, install, and service the right system. OGEAT helps close that gap by connecting demand with technicians whose work can be reviewed and verified.</p>
        """,
    },
    "fighting-solar-misinformation-with-consumer-education": {
        "title": "How better consumer education can reduce solar misinformation",
        "category": "Consumer Education",
        "read_time": 6,
        "date": "May 2026",
        "excerpt": "Adapted from 'Empowering Clarity in Solar Energy,' this post turns a LinkedIn question into a practical framework for trustworthy solar advice.",
        "image": "images/blog-solar-consumer-trust.svg",
        "image_alt": "Illustration of a solar buyer comparing verified information sources and system details",
        "featured": False,
        "sort_order": 4,
        "content": """
            <p>Misinformation remains one of the biggest barriers to healthy solar market growth. When buyers receive conflicting claims about pricing, battery life, panel quality, or expected performance, trust erodes quickly.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Empowering Clarity in Solar Energy.'</strong> The original question asked how the industry can improve information quality and consumer understanding. The answer starts with discipline.</p>
            <h2>Clear claims beat aggressive marketing</h2>
            <p>Installers and sellers should explain what a system can realistically power, how long storage will last, and what maintenance is required. Overpromising may win a sale, but it damages the entire market when systems disappoint.</p>
            <h2>Education should happen before the quote</h2>
            <p>Clients need plain-language guidance on load estimation, battery choices, warranties, and after-sales support before they commit money. The better informed the buyer is, the lower the chance of mismatch and dispute.</p>
            <h2>Transparency should be visible inside the platform</h2>
            <p>That is where marketplaces can help. OGEAT can support better decisions by making technician verification, job scoping, and review workflows easier for both sides of the transaction.</p>
            <h2>Trust compounds when the process is structured</h2>
            <p>Good information is not only about blog posts or sales brochures. It also comes from repeatable workflows: documented scopes, verified providers, and communication that is consistent from first inquiry to completed job.</p>
        """,
    },
    "solar-technicians-grow-off-grid-markets": {
        "title": "Solar technicians are the backbone of off-grid market growth",
        "category": "Technician Network",
        "read_time": 7,
        "date": "May 2026",
        "excerpt": "Adapted from 'Empowering Solar Technicians,' this article connects advocacy, service quality, and local market penetration to technician visibility.",
        "image": "images/blog-ogeat-marketplace.png",
        "image_alt": "Screenshot of the OGEAT solar jobs marketplace homepage",
        "featured": False,
        "sort_order": 5,
        "content": """
            <p>In off-grid markets, technicians do far more than install equipment. They explain the technology, set buyer expectations, troubleshoot failures, and become the people a community trusts when deciding whether solar is worth the investment.</p>
            <p>This piece is adapted from the LinkedIn post <strong>'Empowering Solar Technicians: Pioneers of Off-Grid Solar, Advocacy and Market Penetration.'</strong></p>
            <h2>Technicians are often the first real point of trust</h2>
            <p>Clients rarely begin with a deep technical understanding of solar. They rely on the installer's ability to translate complexity into practical advice. That means the technician is not just a service provider. In many cases, they are the market educator.</p>
            <h2>After-sales support is where reputations are made</h2>
            <p>Installations only create lasting confidence when the system continues to perform. Maintenance, troubleshooting, and responsive communication are what turn one project into repeat referrals.</p>
            <h2>Local presence drives market penetration</h2>
            <p>Technicians who understand local language, expectations, and constraints can bridge the gap between products and communities. Their role is especially important where formal infrastructure is limited and trust is earned person by person.</p>
            <h2>Why a technician marketplace matters</h2>
            <p>OGEAT is built around that reality. Giving skilled technicians more visibility and giving clients a clearer path to verified providers strengthens the entire solar value chain, not just one transaction.</p>
        """,
    },
    "community-trust-drives-renewable-adoption": {
        "title": "Community trust is the real engine behind renewable adoption",
        "category": "Market Development",
        "read_time": 5,
        "date": "May 2026",
        "excerpt": "Adapted from a LinkedIn post on gender, culture, and local advocacy, this article explains why adoption strategies fail when they ignore community dynamics.",
        "image": "images/blog-community-trust.svg",
        "image_alt": "Illustration of community members and a technician discussing a solar project together",
        "featured": False,
        "sort_order": 6,
        "content": """
            <p>Renewable adoption succeeds when solutions are introduced in ways communities can trust, afford, and explain to one another. Technical quality matters, but social fit matters just as much.</p>
            <p>This article adapts a LinkedIn post about cultural context, gender dynamics, financing transparency, and the role of local influencers in renewable uptake.</p>
            <h2>Community participation is not optional</h2>
            <p>Projects are stronger when buyers understand both the short-term and long-term benefits. That requires listening first: how households make decisions, who influences purchasing, and what past experiences shape trust.</p>
            <h2>Bad actors damage the whole market</h2>
            <p>Poor training, misleading promises, and weak after-sales support create skepticism that affects even responsible installers. Integrity is a business advantage because it protects long-term demand.</p>
            <h2>Local advocates accelerate adoption</h2>
            <p>Technicians, community leaders, and respected local voices can explain renewable value in a language and context that people already trust. Their involvement is often the difference between curiosity and action.</p>
            <h2>Platforms can reinforce trust at scale</h2>
            <p>When a marketplace highlights verified technicians, clearer job requirements, and review signals, it makes trust easier to scale without losing the local context that matters most.</p>
        """,
    },
    "portable-lighting-expands-evening-possibilities": {
        "title": "Portable lighting can turn dark hours into productive time",
        "category": "Energy Access",
        "read_time": 4,
        "date": "May 2026",
        "excerpt": "Adapted from an early LinkedIn post about portable lighting, this article focuses on how better light design changes study, work, and safety after sunset.",
        "image": "images/blog-portable-lighting.svg",
        "image_alt": "Illustration of portable solar lanterns enabling study and evening work after sunset",
        "featured": False,
        "sort_order": 7,
        "content": """
            <p>Portable lighting is often treated as the smallest entry point in solar, but its impact can be disproportionate. A reliable lantern or compact home-lighting system changes what people can do after sunset.</p>
            <p>This article is adapted from an earlier LinkedIn reflection on how better portable-light design can turn the night into a time of possibility instead of limitation.</p>
            <h2>Lighting supports education first</h2>
            <p>Students need light that is bright enough, durable enough, and affordable enough to support evening study. When lighting fails too quickly or performs poorly, families lose trust in the wider solar category.</p>
            <h2>Design matters as much as access</h2>
            <p>People do not only need a light source. They need products that hold charge, survive daily handling, and fit real household routines. Practical design choices are often the difference between repeat use and abandonment.</p>
            <h2>Portable systems become market gateways</h2>
            <p>For many buyers, a lantern is the first solar product they ever own. If that experience is reliable, they become more willing to explore larger systems for communication, appliances, or business use.</p>
            <h2>Why this matters for OGEAT</h2>
            <p>Good products still need good technicians and trusted advice. A stronger marketplace helps people move from small first purchases to correctly sized systems and dependable support.</p>
        """,
    },
    "severe-weather-ev-charging-practical-rules": {
        "title": "Severe weather EV charging needs practical planning, not guesswork",
        "category": "E-Mobility",
        "read_time": 5,
        "date": "May 2026",
        "excerpt": "Adapted from the LinkedIn post on severe-weather charging, this article turns broad advice into practical charging priorities for EV owners and installers.",
        "image": "images/house-solar.png",
        "image_alt": "Residential energy system that can support home charging decisions",
        "featured": False,
        "sort_order": 8,
        "content": """
            <p>EV adoption is growing, but weather resilience still gets less attention than it should. Charging strategy changes when conditions become unusually hot, wet, windy, or unstable.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Tips and Considerations for EV in Severe Weather Charging.'</strong></p>
            <h2>Safety starts with the charging environment</h2>
            <p>Drivers need to think beyond connector compatibility. Surface water, unstable wiring, poor enclosure quality, and damaged extension practices can quickly turn routine charging into unnecessary risk.</p>
            <h2>Weather affects performance and planning</h2>
            <p>High temperatures can reduce charging efficiency and place extra stress on batteries and power electronics. In unstable weather periods, it is smarter to plan earlier charging windows and avoid leaving the battery state too low.</p>
            <h2>Home energy systems matter more during disruptions</h2>
            <p>Where grid reliability is weak, home solar and backup design become part of the EV conversation. Charging cannot be treated as a separate topic from household energy resilience.</p>
            <h2>Infrastructure quality will define trust</h2>
            <p>As EV charging grows in Kenya and similar markets, users will judge the category not only by vehicle performance but by the reliability and safety of the charging experience around it.</p>
        """,
    },
    "developing-markets-need-emobility-infrastructure": {
        "title": "E-mobility growth in developing markets depends on infrastructure first",
        "category": "E-Mobility",
        "read_time": 6,
        "date": "May 2026",
        "excerpt": "Adapted from 'Mobility Growth in Developing Countries,' this post explains why transport electrification stalls when charging and service networks lag behind demand.",
        "image": "images/offgrid-system.png",
        "image_alt": "Off-grid energy system relevant to distributed charging infrastructure",
        "featured": False,
        "sort_order": 9,
        "content": """
            <p>Electric mobility is easy to discuss at the level of vehicles and policy targets. It is much harder to scale in places where infrastructure, repair networks, and power reliability are still uneven.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Addressing E-Mobility's Infrastructural Imperatives in Developing Nations.'</strong></p>
            <h2>Vehicles cannot outrun weak infrastructure</h2>
            <p>Adoption slows when users do not know where they will charge, who will service the vehicles, or whether the surrounding power system can support growing demand.</p>
            <h2>Distributed energy should be part of the solution</h2>
            <p>In developing markets, centralized charging networks alone may not be enough. Solar-assisted and distributed charging models can help close gaps in peri-urban and underserved regions.</p>
            <h2>Maintenance networks matter as much as charging points</h2>
            <p>Users need technicians who can inspect systems, diagnose faults, and maintain equipment locally. Without that support layer, confidence erodes quickly.</p>
            <h2>Why marketplaces still matter</h2>
            <p>The transition to e-mobility and solar-backed charging will still depend on trusted local expertise. Visibility for technicians and service providers remains a practical part of adoption.</p>
        """,
    },
    "solar-home-charging-could-shift-periurban-transport": {
        "title": "Solar home charging could reshape peri-urban EV adoption",
        "category": "E-Mobility",
        "read_time": 5,
        "date": "May 2026",
        "excerpt": "Adapted from 'The EV Revolution in Developing Countries,' this article connects home solar, charging convenience, and transport adoption beyond major city centers.",
        "image": "images/blog-home-ev-charging.svg",
        "image_alt": "Illustration of a home with rooftop solar and an electric vehicle charging nearby",
        "featured": False,
        "sort_order": 10,
        "content": """
            <p>The EV conversation in developing countries often centers on cities, fleets, and imported vehicles. But another shift may happen in peri-urban areas where home energy systems can directly support charging behavior.</p>
            <p>This article is adapted from the LinkedIn post <strong>'The EV Revolution in Developing Countries.'</strong></p>
            <h2>Home charging changes the adoption equation</h2>
            <p>When users can combine solar generation with home charging, they reduce dependence on distant public infrastructure and gain more control over charging cost and timing.</p>
            <h2>Peri-urban areas are strategically important</h2>
            <p>These areas often sit between dense city dependency and rural energy constraints. That makes them a strong testing ground for distributed charging patterns tied to residential solar.</p>
            <h2>Energy planning and transport planning are converging</h2>
            <p>Solar sizing, storage decisions, and charging demand now belong in the same design conversation. The more these systems are planned together, the more practical adoption becomes.</p>
            <h2>What the market will need</h2>
            <p>Growth will depend on technicians who can advise on both solar setup and real charging behavior, not just on hardware sales. That is a service gap a specialist marketplace can help close.</p>
        """,
    },
    "master-the-concept-before-sizing-solar": {
        "title": "Solar design gets simpler once the core concepts are understood",
        "category": "Technical Skills",
        "read_time": 5,
        "date": "May 2026",
        "excerpt": "Adapted from 'Master the Concept, Simplify the Complex,' this post argues that strong solar design starts with fundamentals, not shortcuts.",
        "image": "images/blog-solar-blueprint.svg",
        "image_alt": "Illustration of a solar design blueprint with panel, battery, and inverter icons",
        "featured": False,
        "sort_order": 11,
        "content": """
            <p>Many technical jobs feel difficult because the execution is hard. In solar, that is only partly true. A large part of the difficulty comes from weak understanding of the underlying concepts.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Master the Concept, Simplify the Complex.'</strong></p>
            <h2>Fundamentals reduce design errors</h2>
            <p>Load estimation, system losses, battery behavior, inverter limits, and safety requirements are not optional theory. They are the basis of dependable system design.</p>
            <h2>Shortcuts create expensive problems</h2>
            <p>When installers size from habit instead of principle, clients end up with weak performance, early failures, or systems that cannot grow with demand.</p>
            <h2>Concept clarity improves communication too</h2>
            <p>Technicians who understand the fundamentals can explain tradeoffs in simple language. That builds trust and helps clients make better buying decisions.</p>
            <h2>Why this fits the OGEAT model</h2>
            <p>A marketplace works better when buyers meet technicians who can explain the why behind their recommendations, not only the price.</p>
        """,
    },
    "solar-training-should-lead-to-better-field-judgment": {
        "title": "Good solar training should improve field judgment, not just theory",
        "category": "Technical Skills",
        "read_time": 4,
        "date": "May 2026",
        "excerpt": "Adapted from 'Solar training at SEI,' this article focuses on why training matters most when it changes installation decisions in the field.",
        "image": "images/hero-technician.jpg",
        "image_alt": "Technician at work on a solar installation",
        "featured": False,
        "sort_order": 13,
        "content": """
            <p>Training matters, but not all training has the same value. The strongest programs do more than transfer information. They sharpen judgment.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Solar training at SEI.'</strong></p>
            <h2>Field decisions are where learning is tested</h2>
            <p>Roof constraints, shading, wiring routes, battery placement, and safety risks rarely look as clean on site as they do in diagrams. Training should prepare technicians for those messy realities.</p>
            <h2>Judgment improves both safety and cost</h2>
            <p>Well-trained technicians can spot overdesign, underdesign, and hidden risks earlier. That protects both the client and the provider.</p>
            <h2>The best training is visible in the work</h2>
            <p>Clients may not know which institution someone attended, but they will notice whether the installation is thoughtful, clearly explained, and built to last.</p>
        """,
    },
    "certificates-matter-when-backed-by-real-solar-skill": {
        "title": "Certificates matter most when they are backed by real solar skill",
        "category": "Professional Development",
        "read_time": 4,
        "date": "May 2026",
        "excerpt": "Adapted from the LinkedIn post about completing a solar course, this article links certification to actual service credibility.",
        "image": "images/blog-solar-certificate.svg",
        "image_alt": "Illustration of a solar training certificate beside a panel and toolkit",
        "featured": False,
        "sort_order": 14,
        "content": """
            <p>Completing a course and receiving a certificate is a meaningful milestone, but in solar it should be seen as the beginning of stronger responsibility, not the end of learning.</p>
            <p>This article is adapted from the LinkedIn post <strong>'I Completed a solar course and am receiving my certificate.'</strong></p>
            <h2>Certification builds initial confidence</h2>
            <p>It signals that a technician has invested in training and taken the profession seriously. That matters in a market where clients often struggle to judge technical competence quickly.</p>
            <h2>Skill still has to show up in the field</h2>
            <p>Real credibility comes from sizing accurately, installing safely, communicating clearly, and standing behind the work after commissioning.</p>
            <h2>Why visible proof still helps</h2>
            <p>For platforms like OGEAT, certification and verification are useful trust signals. They do not replace reputation, but they help buyers sort credible professionals from noise.</p>
        """,
    },
    "site-visits-teach-what-solar-classrooms-cannot": {
        "title": "Site visits teach lessons that solar classrooms cannot",
        "category": "Field Experience",
        "read_time": 5,
        "date": "May 2026",
        "excerpt": "Adapted from 'Visiting some solar installations in Paonia Colorado,' this article explains why field exposure sharpens installer judgment.",
        "image": "images/blog-site-visit.svg",
        "image_alt": "Illustration of a technician assessing a rooftop solar installation during a site visit",
        "featured": False,
        "sort_order": 15,
        "content": """
            <p>There are some things a technician only learns by walking real installations, seeing what has aged well, and noticing where design decisions succeeded or failed under real conditions.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Visiting some solar installations in Paonia Colorado.'</strong></p>
            <h2>Installed systems reveal practical truth</h2>
            <p>On-site observation shows cable management, component placement, weather exposure, maintenance access, and the long-term consequences of shortcuts in a way classroom diagrams cannot.</p>
            <h2>Field exposure improves design instincts</h2>
            <p>Technicians who regularly observe completed systems make better choices in future work because they understand how installations behave after the handover.</p>
            <h2>Experience is easier to trust when it is visible</h2>
            <p>Clients want proof that a technician understands real projects, not only theory. Marketplaces can support that by making professional credibility easier to assess.</p>
        """,
    },
    "quality-solar-lights-create-trust-in-energy-products": {
        "title": "Quality solar lights do more than illuminate, they build trust",
        "category": "Energy Access",
        "read_time": 3,
        "date": "May 2026",
        "excerpt": "Adapted from the LinkedIn post 'Quality solar lights will never disappoint you,' this article explains why product quality shapes the whole market.",
        "image": "images/blog-solar-lantern.svg",
        "image_alt": "Illustration of a portable solar lantern casting warm light",
        "featured": False,
        "sort_order": 16,
        "content": """
            <p>Low-cost lighting is often a person's first experience with solar. That means a solar light is not only a product. It is also an introduction to the wider energy market.</p>
            <p>This article is adapted from the LinkedIn post <strong>'Quality solar lights will never disappoint you.'</strong></p>
            <h2>First impressions shape adoption</h2>
            <p>When lighting products fail early, buyers often lose confidence in solar generally. When they perform well, people become more open to larger and more useful systems.</p>
            <h2>Quality is a market education tool</h2>
            <p>Reliable products teach buyers that solar can be dependable, convenient, and worth paying for. That creates space for more informed conversations about system upgrades.</p>
            <h2>Good products still need good guidance</h2>
            <p>Even strong entry products work best in a market where technicians, sellers, and platforms set accurate expectations and support buyers after the sale.</p>
        """,
    },
}


def _get_blog_posts():
    posts = [SimpleNamespace(slug=slug, **post_data) for slug, post_data in _BLOG_POSTS.items()]
    posts.sort(key=lambda post: post.sort_order)
    return posts


@bp.get("/blog")
def blog():
    posts = _get_blog_posts()
    current_category = (request.args.get("category") or "").strip()
    category_counts = {}
    for post in posts:
        category_counts[post.category] = category_counts.get(post.category, 0) + 1
    categories = sorted(category_counts)
    filtered_posts = [post for post in posts if not current_category or post.category == current_category]
    featured_post = next((post for post in filtered_posts if post.featured), filtered_posts[0] if filtered_posts else None)
    remaining_posts = [post for post in filtered_posts if not featured_post or post.slug != featured_post.slug]
    recent_posts = posts[:5]
    return render_template(
        "blog.html",
        featured_post=featured_post,
        posts=remaining_posts,
        categories=categories,
        category_counts=category_counts,
        current_category=current_category,
        recent_posts=recent_posts,
    )


@bp.get("/blog/<slug>")
def blog_post(slug):
    post_data = _BLOG_POSTS.get(slug)
    if not post_data:
        abort(404)
    post = SimpleNamespace(**post_data)
    return render_template("blog_post.html", post=post)


# ── Newsletter ─────────────────────────────────────────────────────────────

@bp.get("/newsletter")
def newsletter():
    subscriber_count = Subscriber.query.filter_by(is_active=True).count()
    return render_template("newsletter.html", subscriber_count=subscriber_count)


@bp.route("/contact", methods=["GET", "POST"])
@limiter.limit("5/hour")
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        log_json("ogeat.app", "contact_form_submitted", email=mask_contact(form.email.data), subject=form.subject.data)
        flash("Your message has been sent. We will respond within 48 hours.", "success")
        return redirect(url_for("main.contact"))
    return render_template("contact.html", form=form)


# ── Email capture ──────────────────────────────────────────────────────────

@bp.route("/subscribe", methods=["POST"])
@limiter.limit("5/hour")
def subscribe():
    form = SubscriberForm()
    if form.validate_on_submit():
        existing = Subscriber.query.filter_by(email=form.email.data.lower()).first()
        if existing:
            if not existing.is_active:
                existing.is_active = True
                existing.unsubscribed_at = None
                db.session.commit()
                flash("Welcome back! You have been re-subscribed.", "success")
            else:
                flash("You are already subscribed.", "info")
        else:
            subscriber = Subscriber(
                email=form.email.data.lower(),
                full_name=form.full_name.data or None,
                source=request.form.get("source", "homepage"),
            )
            db.session.add(subscriber)
            log_json("ogeat.app", "new_subscriber", email=mask_contact(form.email.data))
            db.session.commit()
            flash("Thank you for subscribing!", "success")
    else:
        flash("Please enter a valid email address.", "danger")
    return redirect(request.referrer or url_for("main.home"))


@bp.get("/unsubscribe")
def unsubscribe():
    email = request.args.get("email", "").lower()
    if email:
        subscriber = Subscriber.query.filter_by(email=email).first()
        if subscriber:
            subscriber.is_active = False
            from datetime import datetime, timezone
            subscriber.unsubscribed_at = datetime.now(timezone.utc)
            db.session.commit()
            flash("You have been unsubscribed.", "info")
        else:
            flash("Email not found in our subscriber list.", "warning")
    return redirect(url_for("main.home"))


# ── Advertising ────────────────────────────────────────────────────────────

@bp.route("/advertise", methods=["GET", "POST"])
@limiter.limit("3/hour")
def advertise():
    form = AdvertisementRequestForm()
    if form.validate_on_submit():
        ad = Advertisement(
            company_name=form.company_name.data,
            contact_name=form.contact_name.data,
            contact_email=form.contact_email.data.lower(),
            contact_phone=form.contact_phone.data,
            ad_title=form.ad_title.data,
            ad_description=form.ad_description.data,
            website_url=form.website_url.data or None,
            ad_placement=form.ad_placement.data,
        )
        db.session.add(ad)
        log_json("ogeat.app", "ad_request_submitted", company=ad.company_name, email=mask_contact(ad.contact_email))
        db.session.commit()
        flash("Your advertising request has been submitted for review. We will contact you within 48 hours.", "success")
        return redirect(url_for("main.advertise"))
    return render_template("advertise.html", form=form)


@bp.route("/admin/ads", methods=["GET"])
@role_required("admin")
def admin_ads():
    ads = Advertisement.query.order_by(Advertisement.created_at.desc()).all()
    return render_template("admin/ads.html", ads=ads)


@bp.route("/admin/ads/<int:ad_id>", methods=["GET", "POST"])
@role_required("admin")
def admin_ad_review(ad_id):
    ad = Advertisement.query.get_or_404(ad_id)
    form = AdminAdDecisionForm(status=ad.status.value)
    if form.validate_on_submit():
        ad.status = AdvertiserStatus(form.status.data)
        if form.status.data == "approved":
            from datetime import datetime, timezone
            ad.approved_at = datetime.now(timezone.utc)
        ad.admin_note = form.note.data or ad.admin_note
        log_action("ad_review", "advertisement", ad.id, ad.status.value)
        db.session.commit()
        return redirect(url_for("main.admin_ads"))
    return render_template("admin/ad_review.html", ad=ad, form=form)


# ── Solar company directory ────────────────────────────────────────────────

@bp.get("/companies")
def company_directory():
    companies = SolarCompany.query.filter_by(status=CompanyStatus.APPROVED).order_by(SolarCompany.company_name).all()
    approved_ads = Advertisement.query.filter_by(status=AdvertiserStatus.APPROVED).all()
    return render_template("companies.html", companies=companies, ads=approved_ads)


@bp.route("/companies/add", methods=["GET", "POST"])
@limiter.limit("3/hour")
def add_company():
    form = CompanyListingForm()
    if form.validate_on_submit():
        company = SolarCompany(
            company_name=form.company_name.data,
            description=form.description.data,
            services=form.services.data,
            counties_served=form.counties_served.data,
            contact_email=form.contact_email.data.lower(),
            contact_phone=form.contact_phone.data,
            website_url=form.website_url.data or None,
            physical_address=form.physical_address.data or None,
            year_established=form.year_established.data,
            epra_licensed=form.epra_licensed.data,
            submitted_by_email=form.contact_email.data.lower(),
        )
        db.session.add(company)
        log_json("ogeat.app", "company_listing_submitted", company=company.company_name, email=mask_contact(company.contact_email))
        db.session.commit()
        flash("Your company listing has been submitted for admin approval. It will appear in the directory once approved.", "success")
        return redirect(url_for("main.company_directory"))
    return render_template("add_company.html", form=form)


@bp.route("/admin/companies", methods=["GET"])
@role_required("admin")
def admin_companies():
    companies = SolarCompany.query.order_by(SolarCompany.created_at.desc()).all()
    return render_template("admin/companies.html", companies=companies)


@bp.route("/admin/companies/<int:company_id>", methods=["GET", "POST"])
@role_required("admin")
def admin_company_review(company_id):
    company = SolarCompany.query.get_or_404(company_id)
    form = AdminCompanyDecisionForm(status=company.status.value)
    if form.validate_on_submit():
        company.status = CompanyStatus(form.status.data)
        if form.status.data == "approved":
            from datetime import datetime, timezone
            company.approved_at = datetime.now(timezone.utc)
        company.admin_note = form.note.data or company.admin_note
        log_action("company_review", "solar_company", company.id, company.status.value)
        db.session.commit()
        return redirect(url_for("main.admin_companies"))
    return render_template("admin/company_review.html", company=company, form=form)


# ── Admin subscribers view ─────────────────────────────────────────────────

@bp.get("/admin/subscribers")
@role_required("admin")
def admin_subscribers():
    subscribers = Subscriber.query.order_by(Subscriber.subscribed_at.desc()).all()
    return render_template("admin/subscribers.html", subscribers=subscribers)


# ── Delete load sheet item ─────────────────────────────────────────────────

@bp.post("/load-items/<int:item_id>/delete")
@role_required("client")
def delete_load_item(item_id):
    item = LoadSheetItem.query.get_or_404(item_id)
    job = SolarJob.query.filter_by(id=item.job_id, client_id=current_user.id).first_or_404()
    job_id = job.id
    db.session.delete(item)
    log_json("ogeat.app", "load_sheet_item_deleted", job_id=job_id, item_id=item_id)
    db.session.commit()
    flash("Appliance removed.", "info")
    return redirect(url_for("main.load_sheet", job_id=job_id))


# ── Email verification ─────────────────────────────────────────────────────

@bp.route("/verify-email")
def verify_email():
    token = request.args.get("token", "")
    if not token:
        flash("Invalid verification link.", "danger")
        return redirect(url_for("main.login"))
    data = validate_email_verify_token(token)
    if data is None:
        flash("This verification link is invalid or has expired. Please request a new one.", "danger")
        return redirect(url_for("main.login"))
    user = db.session.get(User, data["uid"])
    if not user:
        flash("Account not found.", "danger")
        return redirect(url_for("main.login"))
    if user.is_email_verified:
        flash("Your email is already verified. You can log in.", "info")
        return redirect(url_for("main.login"))
    user.is_email_verified = True
    db.session.commit()
    log_action("email_verified", "user", user.id, f"Email verified: {user.email}")
    flash("Your email has been verified successfully! You can now log in.", "success")
    return redirect(url_for("main.login"))


@bp.route("/resend-verification", methods=["POST"])
@login_required
def resend_verification():
    if current_user.is_email_verified:
        flash("Your email is already verified.", "info")
        return redirect(url_for("main.route_dashboard"))
    _send_verification_email(current_user)
    flash("A new verification email has been sent. Check your inbox.", "success")
    return redirect(url_for("main.route_dashboard"))


# ── Password reset ─────────────────────────────────────────────────────────

@bp.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("main.route_dashboard"))
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user:
            _send_password_reset_email(user)
        # Always show the same message to prevent email enumeration
        flash("If that email is registered, a password reset link has been sent. Check your inbox.", "info")
        return redirect(url_for("main.login"))
    return render_template("auth/forgot_password.html", form=form)


@bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if current_user.is_authenticated:
        return redirect(url_for("main.route_dashboard"))
    token = request.args.get("token", "")
    if not token:
        flash("Invalid reset link.", "danger")
        return redirect(url_for("main.forgot_password"))
    data = validate_password_reset_token(token)
    if data is None:
        flash("This reset link is invalid or has expired. Please request a new one.", "danger")
        return redirect(url_for("main.forgot_password"))
    user = db.session.get(User, data["uid"])
    if not user:
        flash("Account not found.", "danger")
        return redirect(url_for("main.forgot_password"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        log_action("password_reset", "user", user.id, f"Password reset for: {user.email}")
        flash("Your password has been reset successfully. You can now log in.", "success")
        return redirect(url_for("main.login"))
    return render_template("auth/reset_password.html", form=form, token=token)


# ── Error pages ────────────────────────────────────────────────────────────

@bp.app_errorhandler(404)
def page_not_found(e):
    return render_template("errors.html", title="Page not found", message="The page you are looking for does not exist or has been moved."), 404


@bp.app_errorhandler(403)
def forbidden(e):
    return render_template("errors.html", title="Access denied", message="You do not have permission to access this page."), 403


@bp.app_errorhandler(429)
def too_many_requests(e):
    return render_template("errors.html", title="Too many requests", message="You have made too many requests. Please wait a few minutes and try again."), 429


# ── Reviews ────────────────────────────────────────────────────────────────

@bp.route("/jobs/<int:job_id>/review/<int:tech_id>", methods=["GET", "POST"])
@role_required("client")
def review_technician(job_id, tech_id):
    job = SolarJob.query.filter_by(id=job_id, client_id=current_user.id).first_or_404()
    tech_user = User.query.filter_by(id=tech_id, role=Role.TECHNICIAN).first_or_404()
    # Ensure technician applied for this job
    application = JobApplication.query.filter_by(job_id=job_id, technician_id=tech_id).first_or_404()  # noqa: F841
    # Block duplicate reviews
    existing = Review.query.filter_by(
        job_id=job_id, client_id=current_user.id, technician_id=tech_id
    ).first()
    if existing:
        flash("You have already reviewed this technician for that job.", "info")
        return redirect(url_for("main.client_dashboard"))
    form = ReviewForm()
    if form.validate_on_submit():
        review = Review(
            job_id=job_id,
            client_id=current_user.id,
            technician_id=tech_id,
            rating=form.rating.data,
            comment=form.comment.data,
        )
        db.session.add(review)
        db.session.flush()
        # Recompute running average
        all_reviews = Review.query.filter_by(technician_id=tech_id).all()
        avg = sum(r.rating for r in all_reviews) / len(all_reviews)
        tech_user.technician_profile.rating_average = round(avg, 2)
        log_action("review_submitted", "technician_profile", tech_user.technician_profile.id)
        log_json("ogeat.app", "review_submitted", job_id=job_id, technician_id=tech_id, rating=form.rating.data)
        db.session.commit()
        flash("Thank you — your review has been saved.", "success")
        return redirect(url_for("main.client_dashboard"))
    return render_template("client/review.html", form=form, job=job, tech=tech_user)


# ── FAQ ────────────────────────────────────────────────────────────────────

@bp.get("/faq")
def faq():
    return render_template("faq.html")
