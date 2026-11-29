from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import models, schemas
from ..auth import get_current_user, hash_password, require_role
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=List[schemas.UserOut])
def list_users(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return db.query(models.User).order_by(models.User.id.desc()).all()


@router.post("", response_model=schemas.UserOut)
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db), user=Depends(require_role("administrator"))):
    email = payload.email.strip().lower()
    if db.query(models.User).filter(func.lower(models.User.email) == email).first():
        raise HTTPException(status_code=409, detail="This email address is already registered. Please use a different email address or log in to your existing account.")
    u = models.User(
        email=email,
        password_hash=hash_password(payload.password),
        name=payload.name,
        role=payload.role,
        organization=payload.organization or "",
        department=payload.department or "",
        avatar=payload.avatar or (payload.name[:2].upper() if payload.name else ""),
    )
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This email address is already registered. Please use a different email address or log in to your existing account.")
    db.refresh(u)
    return u


@router.put("/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, payload: schemas.UserCreate, db: Session = Depends(get_db), user=Depends(require_role("administrator"))):
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u:
        raise HTTPException(404, "User not found")
    u.name = payload.name
    new_email = payload.email.strip().lower()
    if new_email != (u.email or "").strip().lower() and db.query(models.User).filter(func.lower(models.User.email) == new_email).first():
        raise HTTPException(status_code=409, detail="This email address is already registered. Please use a different email address or log in to your existing account.")
    u.email = new_email
    u.role = payload.role
    u.organization = payload.organization or u.organization
    u.department = payload.department or u.department
    u.avatar = payload.avatar or u.avatar
    if payload.password:
        u.password_hash = hash_password(payload.password)
    db.commit()
    db.refresh(u)
    return u


@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), user=Depends(require_role("administrator"))):
    u = db.query(models.User).filter(models.User.id == user_id).first()
    if not u:
        raise HTTPException(404, "User not found")
    if u.id == user.id:
        raise HTTPException(400, "Cannot delete yourself")
    db.delete(u)
    db.commit()
    return {"ok": True}
