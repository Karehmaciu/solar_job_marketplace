from datetime import datetime, timezone
from enum import Enum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Role(str, Enum):
    CLIENT = "client"
    TECHNICIAN = "technician"
    ADMIN = "admin"


class TechnicianStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class JobStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CLOSED = "closed"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.Enum(Role), nullable=False)
    full_name = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(30), nullable=False, unique=True, index=True)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_email_verified = db.Column(db.Boolean, default=False, nullable=False)
    is_phone_verified = db.Column(db.Boolean, default=False, nullable=False)
    is_suspended = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    client_profile = db.relationship("ClientProfile", back_populates="user", uselist=False)
    technician_profile = db.relationship("TechnicianProfile", back_populates="user", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def has_paid_search_access(self):
        return any(payment.status == PaymentStatus.SUCCESS for payment in self.payments)


class ClientProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    county = db.Column(db.String(80), nullable=False)
    town = db.Column(db.String(80), nullable=False)
    area = db.Column(db.String(120), nullable=False)
    latitude = db.Column(db.Numeric(10, 7))
    longitude = db.Column(db.Numeric(10, 7))
    is_vetted = db.Column(db.Boolean, default=False, nullable=False)
    deletion_requested_at = db.Column(db.DateTime(timezone=True))
    user = db.relationship("User", back_populates="client_profile")


class TechnicianProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    epra_license_number = db.Column(db.String(80), nullable=False, unique=True)
    license_class = db.Column(db.String(20), nullable=False)
    service_areas = db.Column(db.String(255), nullable=False)
    skills = db.Column(db.Text, nullable=False)
    experience = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(TechnicianStatus), default=TechnicianStatus.PENDING, nullable=False)
    rating_average = db.Column(db.Numeric(3, 2), default=0, nullable=False)
    user = db.relationship("User", back_populates="technician_profile")
    license = db.relationship("TechnicianLicense", back_populates="technician", uselist=False)


class TechnicianLicense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    technician_id = db.Column(db.Integer, db.ForeignKey("technician_profile.id"), nullable=False, unique=True)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    content_type = db.Column(db.String(80), nullable=False)
    uploaded_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    technician = db.relationship("TechnicianProfile", back_populates="license")


class SolarJob(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    job_type = db.Column(db.String(80), nullable=False)
    county = db.Column(db.String(80), nullable=False)
    town = db.Column(db.String(80), nullable=False)
    area_public = db.Column(db.String(120), nullable=False)
    exact_location = db.Column(db.String(255))
    budget_kes = db.Column(db.Integer)
    urgency = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(JobStatus), default=JobStatus.PENDING, nullable=False)
    client_contact_released = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    client = db.relationship("User", backref="jobs")
    load_items = db.relationship("LoadSheetItem", back_populates="job", cascade="all, delete-orphan")

    @property
    def total_daily_wh(self):
        return sum(item.daily_wh for item in self.load_items)

    @property
    def total_connected_watts(self):
        return sum(item.connected_watts for item in self.load_items)


class LoadSheetItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("solar_job.id"), nullable=False)
    appliance_name = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    watts = db.Column(db.Integer, nullable=False)
    hours_per_day = db.Column(db.Numeric(5, 2), nullable=False)
    use_period = db.Column(db.String(20), nullable=False)
    load_type = db.Column(db.String(10), nullable=False)
    starting_surge_watts = db.Column(db.Integer)
    job = db.relationship("SolarJob", back_populates="load_items")

    @property
    def connected_watts(self):
        return self.quantity * self.watts

    @property
    def daily_wh(self):
        return float(self.connected_watts) * float(self.hours_per_day)


class JobApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("solar_job.id"), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="submitted", nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    job = db.relationship("SolarJob", backref="applications")
    technician = db.relationship("User", backref="applications")


class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    phone_number = db.Column(db.String(30), nullable=False)
    amount = db.Column(db.Integer, nullable=False, default=200)
    checkout_request_id = db.Column(db.String(120), index=True)
    merchant_request_id = db.Column(db.String(120))
    mpesa_receipt_number = db.Column(db.String(120))
    status = db.Column(db.Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    raw_callback = db.Column(db.JSON)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    user = db.relationship("User", backref="payments")


class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("solar_job.id"), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    technician_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    job = db.relationship("SolarJob", backref="reviews")
    client = db.relationship("User", foreign_keys=[client_id], backref="reviews_given")
    technician = db.relationship("User", foreign_keys=[technician_id], backref="reviews_received")


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    action = db.Column(db.String(80), nullable=False, index=True)
    target_type = db.Column(db.String(80))
    target_id = db.Column(db.Integer)
    ip_address = db.Column(db.String(80))
    details = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class AdminNote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    target_type = db.Column(db.String(80), nullable=False)
    target_id = db.Column(db.Integer, nullable=False)
    note = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


# ── Email capture ──────────────────────────────────────────────────────────

class Subscriber(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    full_name = db.Column(db.String(160))
    source = db.Column(db.String(40), default="homepage")  # homepage, footer, popup
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    subscribed_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    unsubscribed_at = db.Column(db.DateTime(timezone=True))


# ── Advertising system ─────────────────────────────────────────────────────

class AdvertiserStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Advertisement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(200), nullable=False)
    contact_name = db.Column(db.String(160), nullable=False)
    contact_email = db.Column(db.String(255), nullable=False)
    contact_phone = db.Column(db.String(30), nullable=False)
    ad_title = db.Column(db.String(200), nullable=False)
    ad_description = db.Column(db.Text, nullable=False)
    website_url = db.Column(db.String(500))
    ad_placement = db.Column(db.String(40), default="sidebar")  # sidebar, banner, footer
    status = db.Column(db.Enum(AdvertiserStatus), default=AdvertiserStatus.PENDING, nullable=False)
    admin_note = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    approved_at = db.Column(db.DateTime(timezone=True))
    expires_at = db.Column(db.DateTime(timezone=True))


# ── Solar company directory ────────────────────────────────────────────────

class CompanyStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class SolarCompany(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    services = db.Column(db.Text, nullable=False)  # comma-separated
    counties_served = db.Column(db.Text, nullable=False)  # comma-separated
    contact_email = db.Column(db.String(255), nullable=False)
    contact_phone = db.Column(db.String(30), nullable=False)
    website_url = db.Column(db.String(500))
    physical_address = db.Column(db.String(300))
    year_established = db.Column(db.Integer)
    epra_licensed = db.Column(db.Boolean, default=False, nullable=False)
    is_pre_seeded = db.Column(db.Boolean, default=False, nullable=False)  # admin-added vs public request
    status = db.Column(db.Enum(CompanyStatus), default=CompanyStatus.PENDING, nullable=False)
    admin_note = db.Column(db.Text)
    submitted_by_email = db.Column(db.String(255))  # who submitted the request
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    approved_at = db.Column(db.DateTime(timezone=True))
