from fastapi import Request
from sqlalchemy.orm import Session

from models import AuditLog


def log_event(
    db: Session,
    employee_id: str,
    action: str,
    request: Request,
    detail: str | None = None,
) -> None:
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    entry = AuditLog(
        employee_id=employee_id,
        action=action,
        ip_address=ip_address,
        user_agent=user_agent,
        detail=detail,
    )
    db.add(entry)
    db.commit()
