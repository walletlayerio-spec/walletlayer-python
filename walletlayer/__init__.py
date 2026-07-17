import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone

import requests

class WalletLayer:
    def __init__(self, api_key: str, api_secret: str, base_url: str = "https://api.walletlayer.io"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")

    def activate(self, **payload) -> dict:
        return self._request("POST", "/v1/plugin/activate", {"platform": "python", "licensePlan": "free", **payload})

    def create_checkout_session(self, **payload) -> dict:
        return self._request("POST", "/v1/checkout-sessions", payload)

    def verify_payment(self, payment_id: str) -> dict:
        return self._request("GET", f"/v1/payments/{payment_id}/verify")

    def acknowledge_sweep(self, sweep_id: str, **payload) -> dict:
        return self._request("POST", f"/v1/sweeps/{sweep_id}/ack", payload)

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        raw_body = json.dumps(body or {}, separators=(",", ":")) if body else ""
        timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        nonce = secrets.token_hex(16)
        body_hash = hashlib.sha256(raw_body.encode()).hexdigest()
        canonical = "\n".join([method.upper(), path, timestamp, nonce, body_hash])
        signature = hmac.new(self.api_secret.encode(), canonical.encode(), hashlib.sha256).hexdigest()
        response = requests.request(
            method,
            f"{self.base_url}{path}",
            data=raw_body if raw_body else None,
            headers={
                "Content-Type": "application/json",
                "X-WalletLayer-Key": self.api_key,
                "X-WalletLayer-Timestamp": timestamp,
                "X-WalletLayer-Nonce": nonce,
                "X-WalletLayer-Signature": signature,
            },
            timeout=20,
        )
        response.raise_for_status()
        return response.json()
