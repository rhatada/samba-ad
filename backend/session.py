import json
import secrets

import redis as redis_lib
from fastapi import HTTPException, Request, status

from config import REDIS_URL, SESSION_TTL

_redis = redis_lib.from_url(REDIS_URL, decode_responses=True)


def get_redis():
    return _redis


def create_session(user_data: dict) -> str:
    session_id = secrets.token_urlsafe(32)
    key = f"session:{session_id}"
    _redis.setex(key, SESSION_TTL, json.dumps(user_data))
    return session_id


def get_session(session_id: str) -> dict | None:
    key = f"session:{session_id}"
    data = _redis.get(key)
    if data is None:
        return None
    _redis.expire(key, SESSION_TTL)
    return json.loads(data)


def delete_session(session_id: str) -> None:
    _redis.delete(f"session:{session_id}")


def get_current_session(request: Request) -> dict:
    session_id = request.cookies.get("session_id")
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="認証が必要です",
        )
    session = get_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="セッションが無効または期限切れです",
        )
    return session
