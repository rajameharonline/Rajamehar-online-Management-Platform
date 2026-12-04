"""bKash Tokenized Checkout client (grant/refresh token, create, execute, query).

Credentials come from the vault key "bkash": {app_key, app_secret, username, password}.
"""

import requests
from django.conf import settings
from django.core.cache import cache

from common.secrets_store import get_credential

TOKEN_CACHE_KEY = "bkash:id_token"
CONNECT_TIMEOUT = 5
READ_TIMEOUT = 30  # bKash recommends a generous timeout for execute


class BkashError(Exception):
    """bKash answered with an error status code."""


class BkashTimeout(Exception):
    """No answer: the outcome is unknown and must be resolved with query_payment."""


class BkashClient:
    def __init__(self):
        self.base = settings.BKASH_BASE_URL.rstrip("/")
        self.cred = get_credential("bkash")

    def _post(self, path: str, body: dict, headers: dict) -> dict:
        try:
            resp = requests.post(
                f"{self.base}{path}",
                json=body,
                headers=headers,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            raise BkashTimeout(type(exc).__name__) from exc
        if resp.status_code >= 500:
            raise BkashTimeout(f"HTTP {resp.status_code}")
        data = resp.json()
        code = data.get("statusCode")
        if code and code != "0000":
            raise BkashError(f"{code}: {data.get('statusMessage', '')}")
        if "errorCode" in data:
            raise BkashError(f"{data['errorCode']}: {data.get('errorMessage', '')}")
        return data

    def _token(self) -> str:
        token = cache.get(TOKEN_CACHE_KEY)
        if token:
            return token
        data = self._post(
            "/tokenized/checkout/token/grant",
            {"app_key": self.cred["app_key"], "app_secret": self.cred["app_secret"]},
            {"username": self.cred["username"], "password": self.cred["password"]},
        )
        ttl = max(int(data.get("expires_in", 3600)) - 300, 60)
        cache.set(TOKEN_CACHE_KEY, data["id_token"], ttl)
        return data["id_token"]

    def _auth(self) -> dict:
        return {"Authorization": self._token(), "X-APP-Key": self.cred["app_key"]}

    def create_payment(
        self, amount: str, invoice_no: str, payer_ref: str, callback_url: str
    ) -> dict:
        body = {
            "mode": "0011",
            "payerReference": payer_ref,
            "callbackURL": callback_url,
            "amount": amount,
            "currency": "BDT",
            "intent": "sale",
            "merchantInvoiceNumber": invoice_no,
        }
        return self._post("/tokenized/checkout/create", body, self._auth())

    def execute_payment(self, payment_id: str) -> dict:
        return self._post("/tokenized/checkout/execute", {"paymentID": payment_id}, self._auth())

    def query_payment(self, payment_id: str) -> dict:
        return self._post(
            "/tokenized/checkout/payment/status", {"paymentID": payment_id}, self._auth()
        )
