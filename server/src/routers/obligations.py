from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from ..database import get_db
from .. import models, schemas
from ..auth import get_current_user

router = APIRouter(prefix="/api/obligations", tags=["obligations"])


def log_audit(db, user, action, resource, details="", contract_id=None):
    db.add(models.AuditLog(user_id=user.id, user_name=user.name, action=action, resource=resource, details=details, contract_id=contract_id))
    db.commit()


@router.get("", response_model=List[schemas.ObligationOut])
def list_items(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.Obligation).order_by(models.Obligation.id.desc()).all()


@router.post("", response_model=schemas.ObligationOut)
def create_item(payload: schemas.ObligationCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    counter = db.query(models.Setting).filter(models.Setting.key == "obligation_counter").first()
    if not counter:
        max_num = 0
        for (oid,) in db.query(models.Obligation.obligation_id).all():
            if oid and str(oid).startswith("OBL-"):
                try:
                    max_num = max(max_num, int(str(oid).split("-")[1]))
                except ValueError:
                    pass
        max_id = db.query(func.max(models.Obligation.id)).scalar() or 0
        max_num = max(max_num, max_id)
        counter = models.Setting(key="obligation_counter", value=str(max_num))
        db.add(counter)
        db.flush()
    last = int(counter.value or "0") + 1
    counter.value = str(last)
    db.flush()
    data = payload.model_dump(exclude={"obligation_id"})
    o = models.Obligation(**data, obligation_id=f"OBL-{last:03d}")
    db.add(o)
    db.commit()
    db.refresh(o)
    log_audit(db, user, "created", "obligation", o.title, contract_id=payload.contract_id)
    return o


@router.get("/{item_id}", response_model=schemas.ObligationOut)
def get_item(item_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    o = db.query(models.Obligation).filter(models.Obligation.id == item_id).first()
    if not o:
        raise HTTPException(404, "Obligation not found")
    return o


@router.put("/{item_id}", response_model=schemas.ObligationOut)
def update_item(item_id: int, payload: schemas.ObligationUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    o = db.query(models.Obligation).filter(models.Obligation.id == item_id).first()
    if not o:
        raise HTTPException(404, "Obligation not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(o, k, v)
    db.commit()
    db.refresh(o)
    log_audit(db, user, "updated", "obligation", o.title, contract_id=o.contract_id)
    return o


@router.delete("/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    o = db.query(models.Obligation).filter(models.Obligation.id == item_id).first()
    if not o:
        raise HTTPException(404, "Obligation not found")
    title = o.title
    db.delete(o)
    db.commit()
    log_audit(db, user, "deleted", "obligation", title)
    return {"ok": True}
