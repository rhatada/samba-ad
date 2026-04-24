import time

import jwt
import requests
from fastapi import HTTPException, Request, status

from config import KEYCLOAK_CLIENT_ID, KEYCLOAK_ISSUER, KEYCLOAK_JWKS_URL

_jwks_cache: dict = {"keys": [], "fetched_at": 0}
_JWKS_CACHE_TTL = 300


def _get_jwks() -> list[dict]:
    now = time.time()
    if _jwks_cache["keys"] and now - _jwks_cache["fetched_at"] < _JWKS_CACHE_TTL:
        return _jwks_cache["keys"]

    for attempt in range(3):
        try:
            resp = requests.get(KEYCLOAK_JWKS_URL, timeout=5)
            resp.raise_for_status()
            _jwks_cache["keys"] = resp.json()["keys"]
            _jwks_cache["fetched_at"] = now
            return _jwks_cache["keys"]
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    return []


def _find_key(kid: str) -> dict | None:
    keys = _get_jwks()
    for key in keys:
        if key["kid"] == kid:
            return key
    _jwks_cache["fetched_at"] = 0
    keys = _get_jwks()
    for key in keys:
        if key["kid"] == kid:
            return key
    return None


def decode_token(token: str) -> dict:
    try:
        header = jwt.get_unverified_header(token)
    except jwt.DecodeError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "不正なトークンです")

    jwk = _find_key(header.get("kid", ""))
    if jwk is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "トークンの検証鍵が見つかりません")

    public_key = jwt.algorithms.RSAAlgorithm.from_jwk(jwk)

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            issuer=KEYCLOAK_ISSUER,
            audience=KEYCLOAK_CLIENT_ID,
            options={"verify_exp": True},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "トークンの有効期限が切れています")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "トークンが無効です")

    return payload


def get_current_user(request: Request) -> dict:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "認証が必要です")

    token = auth_header[7:]
    payload = decode_token(token)

    return {
        "employee_id": payload.get("employee_id", payload.get("preferred_username", "")),
        "display_name": payload.get("display_name", payload.get("name")),
        "email": payload.get("email"),
        "groups": payload.get("groups", []),
    }
