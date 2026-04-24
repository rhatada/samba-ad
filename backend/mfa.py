import base64
from io import BytesIO

import pyotp
import qrcode


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(secret: str, employee_id: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(
        name=employee_id, issuer_name="Corp App"
    )


def generate_qr_code(uri: str) -> str:
    img = qrcode.make(uri)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def verify_totp(secret: str, code: str) -> bool:
    return pyotp.TOTP(secret).verify(code, valid_window=1)
