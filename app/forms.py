from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileRequired
from wtforms import (
    BooleanField,
    DecimalField,
    EmailField,
    FileField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional

COUNTIES = [
    ("Baringo", "Baringo"),
    ("Bomet", "Bomet"),
    ("Bungoma", "Bungoma"),
    ("Busia", "Busia"),
    ("Elgeyo-Marakwet", "Elgeyo-Marakwet"),
    ("Embu", "Embu"),
    ("Garissa", "Garissa"),
    ("Homa Bay", "Homa Bay"),
    ("Isiolo", "Isiolo"),
    ("Kajiado", "Kajiado"),
    ("Kakamega", "Kakamega"),
    ("Kericho", "Kericho"),
    ("Kiambu", "Kiambu"),
    ("Kilifi", "Kilifi"),
    ("Kirinyaga", "Kirinyaga"),
    ("Kisii", "Kisii"),
    ("Kisumu", "Kisumu"),
    ("Kitui", "Kitui"),
    ("Kwale", "Kwale"),
    ("Laikipia", "Laikipia"),
    ("Lamu", "Lamu"),
    ("Machakos", "Machakos"),
    ("Makueni", "Makueni"),
    ("Mandera", "Mandera"),
    ("Marsabit", "Marsabit"),
    ("Meru", "Meru"),
    ("Migori", "Migori"),
    ("Mombasa", "Mombasa"),
    ("Murang'a", "Murang'a"),
    ("Nairobi", "Nairobi"),
    ("Nakuru", "Nakuru"),
    ("Nandi", "Nandi"),
    ("Narok", "Narok"),
    ("Nyamira", "Nyamira"),
    ("Nyandarua", "Nyandarua"),
    ("Nyeri", "Nyeri"),
    ("Samburu", "Samburu"),
    ("Siaya", "Siaya"),
    ("Taita-Taveta", "Taita-Taveta"),
    ("Tana River", "Tana River"),
    ("Tharaka-Nithi", "Tharaka-Nithi"),
    ("Trans-Nzoia", "Trans-Nzoia"),
    ("Turkana", "Turkana"),
    ("Uasin Gishu", "Uasin Gishu"),
    ("Vihiga", "Vihiga"),
    ("Wajir", "Wajir"),
    ("West Pokot", "West Pokot"),
]

JOB_TYPES = [
    ("New installation", "New installation"),
    ("Troubleshooting", "Troubleshooting"),
    ("Battery replacement", "Battery replacement"),
    ("Inverter issue", "Inverter issue"),
    ("Charge controller issue", "Charge controller issue"),
    ("Solar water pump", "Solar water pump"),
    ("Site inspection", "Site inspection"),
    ("Upgrade or maintenance", "Upgrade or maintenance"),
]


class BaseRegistrationForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(max=160)])
    phone = StringField("Phone number", validators=[DataRequired(), Length(max=30)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])


class ClientRegistrationForm(BaseRegistrationForm):
    county = SelectField("County", choices=COUNTIES, validators=[DataRequired()])
    town = StringField("Town", validators=[DataRequired(), Length(max=80)])
    area = StringField("Estate, village, or area", validators=[DataRequired(), Length(max=120)])
    latitude = DecimalField("Latitude", validators=[Optional()])
    longitude = DecimalField("Longitude", validators=[Optional()])
    submit = SubmitField("Create client account")


class TechnicianRegistrationForm(BaseRegistrationForm):
    epra_license_number = StringField("License number", validators=[DataRequired(), Length(max=80)])
    license_class = SelectField("License class", choices=[("T1", "T1"), ("T2", "T2"), ("T3", "T3")])
    service_areas = StringField("County or service areas", validators=[DataRequired(), Length(max=255)])
    skills = TextAreaField("Skills", validators=[DataRequired(), Length(max=2000)])
    experience = TextAreaField("Experience", validators=[DataRequired(), Length(max=2000)])
    license_document = FileField(
        "License document (PDF, JPG, PNG)",
        validators=[FileRequired(), FileAllowed(["pdf", "jpg", "jpeg", "png"], "Upload a PDF, JPG, JPEG, or PNG.")],
    )
    submit = SubmitField("Submit for verification")


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Log in")


class JobForm(FlaskForm):
    title = StringField("Job title", validators=[DataRequired(), Length(max=160)])
    job_type = SelectField("Job type", choices=JOB_TYPES, validators=[DataRequired()])
    county = SelectField("County", choices=COUNTIES, validators=[DataRequired()])
    town = StringField("Town", validators=[DataRequired(), Length(max=80)])
    area_public = StringField("Public area", validators=[DataRequired(), Length(max=120)])
    exact_location = StringField("Exact location", validators=[Optional(), Length(max=255)])
    budget_kes = IntegerField("Budget KES", validators=[Optional(), NumberRange(min=0)])
    urgency = SelectField("Urgency", choices=[("Flexible", "Flexible"), ("This week", "This week"), ("Urgent", "Urgent")])
    description = TextAreaField("Description", validators=[DataRequired(), Length(max=3000)])
    submit = SubmitField("Post job for approval")


class LoadItemForm(FlaskForm):
    appliance_name = StringField("Appliance", validators=[DataRequired(), Length(max=120)])
    quantity = IntegerField("Quantity", validators=[DataRequired(), NumberRange(min=1, max=1000)])
    watts = IntegerField("Watts", validators=[DataRequired(), NumberRange(min=1, max=100000)])
    hours_per_day = DecimalField("Hours per day", validators=[DataRequired(), NumberRange(min=0, max=24)])
    use_period = SelectField("Use period", choices=[("Day", "Day"), ("Night", "Night"), ("Both", "Both")])
    load_type = SelectField("AC or DC", choices=[("AC", "AC"), ("DC", "DC")])
    starting_surge_watts = IntegerField("Starting surge watts", validators=[Optional(), NumberRange(min=0)])
    submit = SubmitField("Add appliance")


class ApplicationForm(FlaskForm):
    message = TextAreaField("Message to client", validators=[DataRequired(), Length(max=1200)])
    submit = SubmitField("Apply")


class ReviewForm(FlaskForm):
    rating = SelectField(
        "Rating",
        choices=[(1, "1 star"), (2, "2 stars"), (3, "3 stars"), (4, "4 stars"), (5, "5 stars")],
        coerce=int,
        validators=[DataRequired(), NumberRange(min=1, max=5)],
    )
    comment = TextAreaField("Comment (optional)", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Submit review")


class PaymentForm(FlaskForm):
    phone_number = StringField("M-Pesa phone number", validators=[DataRequired(), Length(max=30)])
    submit = SubmitField("Pay KES 200")


class AdminTechnicianDecisionForm(FlaskForm):
    status = SelectField("Status", choices=[("pending", "Pending"), ("verified", "Verified"), ("rejected", "Rejected"), ("suspended", "Suspended")])
    note = TextAreaField("Verification note", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save decision")


class AdminClientDecisionForm(FlaskForm):
    status = SelectField("Status", choices=[("pending", "Pending"), ("approved", "Approved"), ("suspended", "Suspended")])
    note = TextAreaField("Admin note", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save client decision")


class AdminJobDecisionForm(FlaskForm):
    status = SelectField("Status", choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"), ("closed", "Closed")])
    note = TextAreaField("Admin note", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save job decision")


class SubscriberForm(FlaskForm):
    email = EmailField("Email address", validators=[DataRequired(), Email(), Length(max=255)])
    full_name = StringField("Your name", validators=[Optional(), Length(max=160)])
    submit = SubmitField("Subscribe")


class AdvertisementRequestForm(FlaskForm):
    company_name = StringField("Company name", validators=[DataRequired(), Length(max=200)])
    contact_name = StringField("Contact person", validators=[DataRequired(), Length(max=160)])
    contact_email = EmailField("Contact email", validators=[DataRequired(), Email(), Length(max=255)])
    contact_phone = StringField("Phone number", validators=[DataRequired(), Length(max=30)])
    ad_title = StringField("Ad title / headline", validators=[DataRequired(), Length(max=200)])
    ad_description = TextAreaField("Ad description", validators=[DataRequired(), Length(max=2000)])
    website_url = StringField("Website URL", validators=[Optional(), Length(max=500)])
    ad_placement = SelectField("Preferred placement", choices=[
        ("sidebar", "Sidebar"), ("banner", "Top banner"), ("footer", "Footer section")
    ])
    submit = SubmitField("Submit ad request")


class AdminAdDecisionForm(FlaskForm):
    status = SelectField("Status", choices=[
        ("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"), ("expired", "Expired")
    ])
    note = TextAreaField("Admin note", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save decision")


class CompanyListingForm(FlaskForm):
    company_name = StringField("Company name", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("About the company", validators=[DataRequired(), Length(max=3000)])
    services = StringField("Services offered", validators=[DataRequired(), Length(max=500)],
                           description="e.g. Installation, Maintenance, Battery supply")
    counties_served = StringField("Counties served", validators=[DataRequired(), Length(max=500)],
                                  description="e.g. Nairobi, Mombasa, Kisumu")
    contact_email = EmailField("Contact email", validators=[DataRequired(), Email(), Length(max=255)])
    contact_phone = StringField("Phone number", validators=[DataRequired(), Length(max=30)])
    website_url = StringField("Website URL", validators=[Optional(), Length(max=500)])
    physical_address = StringField("Physical address", validators=[Optional(), Length(max=300)])
    year_established = IntegerField("Year established", validators=[Optional(), NumberRange(min=1900, max=2030)])
    epra_licensed = BooleanField("Licensed / certified")
    submit = SubmitField("Submit for approval")


class AdminCompanyDecisionForm(FlaskForm):
    status = SelectField("Status", choices=[
        ("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")
    ])
    note = TextAreaField("Admin note", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save decision")


class ContactForm(FlaskForm):
    full_name = StringField("Your name", validators=[DataRequired(), Length(max=160)])
    email = EmailField("Your email", validators=[DataRequired(), Email(), Length(max=255)])
    subject = StringField("Subject", validators=[DataRequired(), Length(max=200)])
    message = TextAreaField("Message", validators=[DataRequired(), Length(max=3000)])
    submit = SubmitField("Send message")


class ForgotPasswordForm(FlaskForm):
    email = EmailField("Your registered email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send reset link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField("Confirm new password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Reset password")


class ResendVerificationForm(FlaskForm):
    submit = SubmitField("Resend verification email")
