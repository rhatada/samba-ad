import hashlib
import hmac
import json
import time

from config import SECRET_KEY


def _create_temp_token(payload: dict, ttl: int = 300) -> str:
    payload["exp"] = int(time.time()) + ttl
    data = json.dumps(payload, sort_keys=True)
    sig = hmac.new(SECRET_KEY.encode(), data.encode(), hashlib.sha256).hexdigest()
    encoded = json.dumps({"data": data, "sig": sig})
    return encoded


def _verify_temp_token(token: str) -> dict | None:
    try:
        parsed = json.loads(token)
        data = parsed["data"]
        sig = parsed["sig"]
    except (json.JSONDecodeError, KeyError):
        return None

    expected = hmac.new(SECRET_KEY.encode(), data.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None

    payload = json.loads(data)
    if payload.get("exp", 0) < int(time.time()):
        return None

    return payload


def create_mfa_token(employee_id: str) -> str:
    return _create_temp_token({"employee_id": employee_id, "purpose": "mfa"})


def create_setup_token(employee_id: str) -> str:
    return _create_temp_token({"employee_id": employee_id, "purpose": "mfa_setup"})


def verify_mfa_token(token: str) -> str | None:
    payload = _verify_temp_token(token)
    if payload is None or payload.get("purpose") != "mfa":
        return None
    return payload.get("employee_id")


def verify_setup_token(token: str) -> str | None:
    payload = _verify_temp_token(token)
    if payload is None or payload.get("purpose") != "mfa_setup":
        return None
    return payload.get("employee_id")
