from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import ActivityStatus, ErrorCode, RegistrationStatus
from app.core.exceptions import AppError
from app.core.response import page_data
from app.core.time import fmt, now
from app.models.activity import Activity
from app.models.checkin import Checkin
from app.models.registration import Registration
from app.models.user import User
from app.services.activity_service import escape_like


def checkin_to_dict(checkin: Checkin, activity_id: int, user_id: int) -> dict[str, Any]:
    return {
        "id": checkin.id,
        "registration_id": checkin.registration_id,
        "activity_id": activity_id,
        "user_id": user_id,
        "operator_id": checkin.operator_id,
        "checkin_time": fmt(checkin.checkin_time),
        "created_at": fmt(checkin.created_at),
    }


def create_checkin(db: Session, registration_id: int, operator_id: int) -> dict[str, Any]:
    try:
        reg0 = db.get(Registration, registration_id)
        if reg0 is None:
            raise AppError(ErrorCode.NOT_FOUND)
        activity = db.execute(
            select(Activity).where(Activity.id == reg0.activity_id).with_for_update()
        ).scalar_one_or_none()
        reg = db.execute(
            select(Registration).where(Registration.id == registration_id).with_for_update()
        ).scalar_one_or_none()
        if reg is None or activity is None:
            raise AppError(ErrorCode.NOT_FOUND)
        if reg.status != RegistrationStatus.REGISTERED.value:
            raise AppError(ErrorCode.NO_VALID_REGISTRATION)
        if activity.status != ActivityStatus.PUBLISHED.value:
            raise AppError(ErrorCode.STATUS_CONFLICT)
        current = now()
        if current >= activity.end_time:
            raise AppError(ErrorCode.ACTIVITY_ENDED)
        exists = db.execute(
            select(Checkin.id).where(Checkin.registration_id == registration_id)
        ).scalar_one_or_none()
        if exists is not None:
            raise AppError(ErrorCode.ALREADY_CHECKED_IN)
        checkin = Checkin(
            registration_id=registration_id,
            operator_id=operator_id,
            checkin_time=current,
            created_at=current,
        )
        db.add(checkin)
        db.commit()
        db.refresh(checkin)
        return checkin_to_dict(checkin, activity.id, reg.user_id)
    except AppError:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise AppError(ErrorCode.ALREADY_CHECKED_IN) from exc


def list_roster(
    db: Session,
    activity_id: int,
    page: int,
    page_size: int,
    keyword: str | None = None,
    checkin_status: str = "all",
) -> dict[str, Any]:
    if checkin_status not in ("all", "checked_in", "not_checked_in"):
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：checkin_status 取值不合法")
    if keyword is not None and len(keyword) > 50:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：keyword 不能超过 50 个字符")
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise AppError(ErrorCode.NOT_FOUND)
    if activity.status == ActivityStatus.DRAFT.value:
        return page_data([], 0, page, page_size)

    conditions = [
        Registration.activity_id == activity_id,
        Registration.status == RegistrationStatus.REGISTERED.value,
    ]
    if keyword:
        kw = escape_like(keyword.strip())
        if kw:
            pattern = f"%{kw}%"
            conditions.append(
                or_(
                    User.username.ilike(pattern, escape="\\"),
                    User.real_name.ilike(pattern, escape="\\"),
                )
            )
    if checkin_status == "checked_in":
        conditions.append(Checkin.id.is_not(None))
    elif checkin_status == "not_checked_in":
        conditions.append(Checkin.id.is_(None))

    base = (
        select(Registration.id)
        .join(User, User.id == Registration.user_id)
        .outerjoin(Checkin, Checkin.registration_id == Registration.id)
        .where(*conditions)
    )
    total = int(db.execute(select(func.count()).select_from(base.subquery())).scalar_one())
    rows = db.execute(
        select(Registration, User, Checkin)
        .join(User, User.id == Registration.user_id)
        .outerjoin(Checkin, Checkin.registration_id == Registration.id)
        .where(*conditions)
        .order_by(Registration.id.asc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    ).all()
    items = [
        {
            "registration_id": reg.id,
            "user_id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "registered_at": fmt(reg.registered_at),
            "checked_in": checkin is not None,
            "checkin_time": fmt(checkin.checkin_time) if checkin is not None else None,
        }
        for reg, user, checkin in rows
    ]
    return page_data(items, total, page, page_size)
