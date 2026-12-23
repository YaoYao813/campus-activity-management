from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import ErrorCode, UserRole
from app.core.exceptions import AppError
from app.core.security import create_token, hash_password, verify_password
from app.core.time import now
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.common import user_to_dict


def _auth_data(user: User) -> dict[str, Any]:
    return {
        "token": create_token(user.id, user.role),
        "token_type": "Bearer",
        "user": user_to_dict(user),
    }


def register(db: Session, data: RegisterRequest) -> dict[str, Any]:
    existing = db.execute(select(User).where(User.username == data.username)).scalar_one_or_none()
    if existing is not None:
        raise AppError(ErrorCode.USERNAME_EXISTS)
    current = now()
    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        real_name=data.real_name,
        role=UserRole.STUDENT.value,
        created_at=current,
        updated_at=current,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(ErrorCode.USERNAME_EXISTS) from exc
    db.refresh(user)
    return _auth_data(user)


def login(db: Session, data: LoginRequest) -> dict[str, Any]:
    user = db.execute(select(User).where(User.username == data.username)).scalar_one_or_none()
    if user is None or not verify_password(data.password, user.password_hash):
        raise AppError(ErrorCode.LOGIN_FAILED)
    return _auth_data(user)


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError(ErrorCode.UNAUTHORIZED)
    return user
