import click
from flask import current_app

from .extensions import db
from .models import CompanyStatus, Role, SolarCompany, User


def register_cli(app):
    @app.cli.command("init-db")
    def init_db():
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--phone", prompt=True)
    @click.password_option()
    def create_admin(name, email, phone, password):
        if User.query.filter_by(email=email.lower()).first():
            raise click.ClickException("A user with that email already exists.")
        admin = User(role=Role.ADMIN, full_name=name, email=email.lower(), phone=phone, is_email_verified=True, is_phone_verified=True)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Admin created for {current_app.name}.")

    @app.cli.command("seed-companies")
    def seed_companies():
        """Pre-seed verified Kenyan solar companies into the directory."""
        companies = [
            {
                "company_name": "Davis & Shirtliff",
                "description": "One of East Africa's largest solar energy distributors. Offers solar water pumps, solar panels, inverters, and complete off-grid systems.",
                "services": "Solar water pumping, Panel supply, Inverters, Off-grid systems, Water treatment",
                "counties_served": "Nairobi, Mombasa, Kisumu, Nakuru, Eldoret, Nanyuki, Nyeri, Meru",
                "contact_email": "info@davisandshirtliff.com",
                "contact_phone": "+254 20 6968000",
                "website_url": "https://www.davisandshirtliff.com",
                "physical_address": "Dundori Road, Off Mombasa Road, Nairobi",
                "year_established": 1946,
                "epra_licensed": True,
            },
            {
                "company_name": "Chloride Exide Kenya",
                "description": "Major manufacturer and supplier of solar batteries, inverters, and complete solar power solutions across Kenya.",
                "services": "Solar batteries, Inverters, Charge controllers, Complete solar systems",
                "counties_served": "Nairobi, Mombasa, Kisumu, Nakuru, Eldoret, Thika",
                "contact_email": "info@chlorideexide.com",
                "contact_phone": "+254 20 3955000",
                "website_url": "https://www.chlorideexide.com",
                "physical_address": "Enterprise Road, Industrial Area, Nairobi",
                "year_established": 1969,
                "epra_licensed": True,
            },
            {
                "company_name": "M-KOPA",
                "description": "Pay-as-you-go solar energy provider offering affordable solar home systems to off-grid households across Kenya.",
                "services": "Solar home systems, Pay-as-you-go solar, Mobile-linked solar",
                "counties_served": "Nairobi, Mombasa, Kisumu, Kakamega, Bungoma, Kitui, Machakos, Nakuru",
                "contact_email": "info@m-kopa.com",
                "contact_phone": "+254 20 7600360",
                "website_url": "https://www.m-kopa.com",
                "physical_address": "Nairobi Garage, Ngong Road, Nairobi",
                "year_established": 2011,
                "epra_licensed": True,
            },
            {
                "company_name": "SolarNow Kenya",
                "description": "Provides high-quality solar home systems, commercial solar, and solar water heating solutions with financing options.",
                "services": "Solar home systems, Commercial solar, Solar water heaters, Financing",
                "counties_served": "Nairobi, Kiambu, Kajiado, Machakos, Nakuru, Kisumu",
                "contact_email": "info@solarnow.eu",
                "contact_phone": "+254 700 000000",
                "website_url": "https://www.solarnow.eu",
                "physical_address": "Nairobi",
                "year_established": 2013,
                "epra_licensed": True,
            },
            {
                "company_name": "Azuri Technologies Kenya",
                "description": "Award-winning off-grid solar company providing pay-as-you-go solar TV and power solutions to rural Kenya.",
                "services": "Pay-as-you-go solar, Solar TV systems, Solar home systems",
                "counties_served": "Nairobi, Western Kenya, Rift Valley, Central Kenya",
                "contact_email": "info@azuri-technologies.com",
                "contact_phone": "+254 20 2000000",
                "website_url": "https://www.azuri-technologies.com",
                "physical_address": "Nairobi",
                "year_established": 2012,
                "epra_licensed": True,
            },
            {
                "company_name": "Solinc East Africa",
                "description": "Kenyan manufacturer of solar panels. One of the few local panel manufacturers in East Africa.",
                "services": "Solar panel manufacturing, Panel supply, Custom solar solutions",
                "counties_served": "Nairobi, Mombasa, Kisumu, Nakuru, Eldoret",
                "contact_email": "info@solinc.co.ke",
                "contact_phone": "+254 20 2430504",
                "website_url": "https://www.solinc.co.ke",
                "physical_address": "Gilgil, Nakuru County",
                "year_established": 2006,
                "epra_licensed": True,
            },
            {
                "company_name": "Greenlight Planet (Sun King)",
                "description": "Global solar company selling affordable Sun King solar lanterns and home systems widely across Kenya.",
                "services": "Solar lanterns, Solar home systems, Pay-as-you-go solar",
                "counties_served": "Nairobi, Mombasa, Kisumu, Nakuru, Machakos, Kitui, Turkana",
                "contact_email": "info@greenlightplanet.com",
                "contact_phone": "+254 20 5000000",
                "website_url": "https://www.sunking.com",
                "physical_address": "Nairobi",
                "year_established": 2009,
                "epra_licensed": True,
            },
            {
                "company_name": "Strauss Energy",
                "description": "Kenyan clean energy company specializing in building-integrated photovoltaics (BIPV) and solar roofing tiles.",
                "services": "Solar roof tiles, BIPV, Commercial solar, Residential solar",
                "counties_served": "Nairobi, Kiambu, Kajiado, Nakuru, Mombasa",
                "contact_email": "info@straussenergy.com",
                "contact_phone": "+254 20 8000000",
                "website_url": "https://www.straussenergy.com",
                "physical_address": "Nairobi",
                "year_established": 2015,
                "epra_licensed": True,
            },
            {
                "company_name": "Fuya Energy",
                "description": "Solar installation and maintenance company serving residential and commercial clients in Kenya.",
                "services": "Solar installation, Maintenance, Battery systems, Inverter supply",
                "counties_served": "Nairobi, Kiambu, Machakos, Kajiado, Nakuru",
                "contact_email": "info@fuyaenergy.co.ke",
                "contact_phone": "+254 722 000000",
                "website_url": "https://www.fuyaenergy.co.ke",
                "physical_address": "Nairobi",
                "year_established": 2016,
                "epra_licensed": True,
            },
            {
                "company_name": "PowerPoint Systems EA",
                "description": "Leading UPS, inverter, and solar power solutions provider in East Africa with over 20 years of experience.",
                "services": "Inverters, UPS systems, Solar panels, Battery banks, Charge controllers",
                "counties_served": "Nairobi, Mombasa, Kisumu, Nakuru",
                "contact_email": "info@powerpoint.co.ke",
                "contact_phone": "+254 20 3597900",
                "website_url": "https://www.powerpoint.co.ke",
                "physical_address": "Parklands, Nairobi",
                "year_established": 2001,
                "epra_licensed": True,
            },
        ]

        added = 0
        for data in companies:
            if not SolarCompany.query.filter_by(company_name=data["company_name"]).first():
                company = SolarCompany(**data, is_pre_seeded=True, status=CompanyStatus.APPROVED)
                db.session.add(company)
                added += 1

        db.session.commit()
        click.echo(f"Seeded {added} solar companies ({len(companies) - added} already existed).")
