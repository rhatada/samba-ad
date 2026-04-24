from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from audit import log_event
from auth import (
    create_mfa_token,
    create_setup_token,
    verify_mfa_token,
    verify_setup_token,
)
from database import Base, engine, get_db
from ldap_auth import authenticate_user, is_mfa_required
from mfa import generate_qr_code, generate_totp_secret, get_totp_uri, verify_totp
from models import AuditLog, User
from session import create_session, delete_session, get_current_session

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

COOKIE_SETTINGS = {
    "key": "session_id",
    "httponly": True,
    "samesite": "lax",
    "secure": False,
    "max_age": 3600,
}


# --- Schemas ---


class LoginRequest(BaseModel):
    employee_id: str
    password: str


class MfaVerifyRequest(BaseModel):
    mfa_token: str
    code: str


class MfaSetupRequest(BaseModel):
    setup_token: str


class MfaSetupConfirmRequest(BaseModel):
    setup_token: str
    code: str


class UserOut(BaseModel):
    employee_id: str
    display_name: str | None
    email: str | None
    groups: list[str]
    mfa_enabled: bool


class AuditLogOut(BaseModel):
    id: int
    timestamp: str
    employee_id: str
    action: str
    ip_address: str | None
    user_agent: str | None
    detail: str | None


# --- Helpers ---


def _upsert_user(db: Session, ad_info: dict) -> User:
    user = db.query(User).filter(User.employee_id == ad_info["employee_id"]).first()
    if user is None:
        user = User(
            employee_id=ad_info["employee_id"],
            display_name=ad_info.get("display_name"),
            email=ad_info.get("email"),
            groups=",".join(ad_info.get("groups", [])),
        )
        db.add(user)
    else:
        user.display_name = ad_info.get("display_name")
        user.email = ad_info.get("email")
        user.groups = ",".join(ad_info.get("groups", []))
    db.commit()
    db.refresh(user)
    return user


def _build_session_data(user: User) -> dict:
    return {
        "employee_id": user.employee_id,
        "display_name": user.display_name,
        "email": user.email,
        "groups": user.groups.split(",") if user.groups else [],
        "mfa_enabled": user.totp_enabled,
    }


def _set_session_cookie(response: Response, session_id: str) -> None:
    response.set_cookie(value=session_id, **COOKIE_SETTINGS)


# --- Endpoints ---


@app.post("/api/login")
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    ad_info = authenticate_user(body.employee_id, body.password)
    if ad_info is None:
        log_event(db, body.employee_id, "login_failed", request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="社員番号またはパスワードが正しくありません",
        )

    user = _upsert_user(db, ad_info)
    groups = ad_info.get("groups", [])

    if is_mfa_required(groups):
        if user.totp_enabled and user.totp_secret:
            token = create_mfa_token(user.employee_id)
            log_event(db, user.employee_id, "mfa_prompted", request)
            return {"status": "mfa_required", "mfa_token": token}
        else:
            token = create_setup_token(user.employee_id)
            log_event(db, user.employee_id, "mfa_setup_prompted", request)
            return {"status": "mfa_setup_required", "setup_token": token}

    session_id = create_session(_build_session_data(user))
    _set_session_cookie(response, session_id)
    log_event(db, user.employee_id, "login_success", request)
    return {"status": "success"}


@app.post("/api/mfa/verify")
def mfa_verify(body: MfaVerifyRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    employee_id = verify_mfa_token(body.mfa_token)
    if employee_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFAトークンが無効または期限切れです",
        )

    user = db.query(User).filter(User.employee_id == employee_id).first()
    if user is None or not user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="ユーザーが見つかりません",
        )

    if not verify_totp(user.totp_secret, body.code):
        log_event(db, employee_id, "mfa_failed", request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="認証コードが正しくありません",
        )

    session_id = create_session(_build_session_data(user))
    _set_session_cookie(response, session_id)
    log_event(db, employee_id, "mfa_verified", request)
    return {"status": "success"}


@app.post("/api/mfa/setup")
def mfa_setup(body: MfaSetupRequest, db: Session = Depends(get_db)):
    employee_id = verify_setup_token(body.setup_token)
    if employee_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="セットアップトークンが無効または期限切れです",
        )

    user = db.query(User).filter(User.employee_id == employee_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ユーザーが見つかりません",
        )

    secret = generate_totp_secret()
    user.totp_secret = secret
    db.commit()

    uri = get_totp_uri(secret, employee_id)
    qr_code = generate_qr_code(uri)
    return {"qr_code": qr_code, "secret": secret}


@app.post("/api/mfa/setup/confirm")
def mfa_setup_confirm(
    body: MfaSetupConfirmRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    employee_id = verify_setup_token(body.setup_token)
    if employee_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="セットアップトークンが無効または期限切れです",
        )

    user = db.query(User).filter(User.employee_id == employee_id).first()
    if user is None or not user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ユーザーが見つかりません",
        )

    if not verify_totp(user.totp_secret, body.code):
        log_event(db, employee_id, "mfa_setup_failed", request)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="認証コードが正しくありません",
        )

    user.totp_enabled = True
    db.commit()

    session_id = create_session(_build_session_data(user))
    _set_session_cookie(response, session_id)
    log_event(db, employee_id, "mfa_setup", request)
    return {"status": "success"}


@app.post("/api/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    session_id = request.cookies.get("session_id")
    employee_id = "unknown"
    if session_id:
        from session import get_session

        session = get_session(session_id)
        if session:
            employee_id = session.get("employee_id", "unknown")
        delete_session(session_id)

    response.delete_cookie("session_id")
    log_event(db, employee_id, "logout", request)
    return {"status": "logged_out"}


@app.get("/api/me", response_model=UserOut)
def me(session: dict = Depends(get_current_session)):
    return UserOut(
        employee_id=session["employee_id"],
        display_name=session.get("display_name"),
        email=session.get("email"),
        groups=session.get("groups", []),
        mfa_enabled=session.get("mfa_enabled", False),
    )


@app.get("/api/audit-logs")
def audit_logs(
    page: int = 1,
    per_page: int = 50,
    session: dict = Depends(get_current_session),
    db: Session = Depends(get_db),
):
    groups = session.get("groups", [])
    if "Domain Admins" not in groups and "Administrators" not in groups:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="管理者権限が必要です",
        )

    offset = (page - 1) * per_page
    total = db.query(AuditLog).count()
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.timestamp.desc())
        .offset(offset)
        .limit(per_page)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": [
            AuditLogOut(
                id=log.id,
                timestamp=log.timestamp.isoformat() if log.timestamp else "",
                employee_id=log.employee_id,
                action=log.action,
                ip_address=log.ip_address,
                user_agent=log.user_agent,
                detail=log.detail,
            )
            for log in logs
        ],
    }
