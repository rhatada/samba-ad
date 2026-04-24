from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from audit import log_event
from database import Base, engine, get_db
from keycloak import get_current_user
from models import AuditLog

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Schemas ---


class UserOut(BaseModel):
    employee_id: str
    display_name: str | None
    email: str | None
    groups: list[str]


class AuditLogOut(BaseModel):
    id: int
    timestamp: str
    employee_id: str
    action: str
    ip_address: str | None
    user_agent: str | None
    detail: str | None


# --- Endpoints ---


@app.post("/api/logout")
def logout(request: Request, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    log_event(db, user["employee_id"], "logout", request)
    return {"status": "logged_out"}


@app.get("/api/me", response_model=UserOut)
def me(user: dict = Depends(get_current_user)):
    return UserOut(
        employee_id=user["employee_id"],
        display_name=user.get("display_name"),
        email=user.get("email"),
        groups=user.get("groups", []),
    )


@app.get("/api/audit-logs")
def audit_logs(
    page: int = 1,
    per_page: int = 50,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    groups = user.get("groups", [])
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
