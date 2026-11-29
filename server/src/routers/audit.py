from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import models, schemas
from ..auth import get_current_user

router = APIRouter(prefix="/api/audit-logs", tags=["audit"])


@router.get("", response_model=List[schemas.AuditLogOut])
def list_logs(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(500).all()

@router.post("", response_model=schemas.AuditLogOut)
def create_log(payload: schemas.AuditLogCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    entry = models.AuditLog(
        user_id=user.id,
        user_name=user.name,
        action=payload.action or "comment",
        resource=payload.resource or "contract",
        details=payload.details or "",
        contract_id=payload.contract_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
