import base64
from datetime import datetime

import requests
from flask import current_app


class MpesaClient:
    def __init__(self):
        self.env = current_app.config["MPESA_ENV"]
        self.base_url = "https://sandbox.safaricom.co.ke" if self.env == "sandbox" else "https://api.safaricom.co.ke"

    def _access_token(self):
        key = current_app.config["MPESA_CONSUMER_KEY"]
        secret = current_app.config["MPESA_CONSUMER_SECRET"]
        response = requests.get(
            f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials",
            auth=(key, secret),
            timeout=20,
        )
        response.raise_for_status()
        return response.json()["access_token"]

    def stk_push(self, phone_number, amount, account_reference):
        shortcode = current_app.config["MPESA_SHORTCODE"]
        passkey = current_app.config["MPESA_PASSKEY"]
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password = base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode()).decode()
        payload = {
            "BusinessShortCode": shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone_number,
            "PartyB": shortcode,
            "PhoneNumber": phone_number,
            "CallBackURL": current_app.config["MPESA_CALLBACK_URL"],
            "AccountReference": account_reference,
            "TransactionDesc": "Off Grid Energy Alternative Technologies technician search access",
        }
        response = requests.post(
            f"{self.base_url}/mpesa/stkpush/v1/processrequest",
            json=payload,
            headers={"Authorization": f"Bearer {self._access_token()}"},
            timeout=20,
        )
        response.raise_for_status()
        return response.json()
