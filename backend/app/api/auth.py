from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db
from app.core.response import success
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.common import user_to_dict
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    return success(auth_service.register(db, data))


@router.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    return success(auth_service.login(db, data))


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return success(user_to_dict(user))
