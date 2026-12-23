from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import ActivityStatus, ErrorCode, RegistrationStatus
from app.core.exceptions import AppError
from app.core.response import page_data
from app.core.time import fmt, now
from app.models.activity import Activity
from app.models.checkin import Checkin
from app.models.registration import Registration


def registration_to_dict(reg: Registration) -> dict[str, Any]:
    return {
        "id": reg.id,
        "activity_id": reg.activity_id,
        "user_id": reg.user_id,
        "status": reg.status,
        "registered_at": fmt(reg.registered_at),
        "cancelled_at": fmt(reg.cancelled_at),
        "created_at": fmt(reg.created_at),
        "updated_at": fmt(reg.updated_at),
    }


def register_activity(db: Session, activity_id: int, user_id: int) -> dict[str, Any]:
    try:
        activity = db.execute(
            select(Activity).where(Activity.id == activity_id).with_for_update()
        ).scalar_one_or_none()
        if activity is None:
            raise AppError(ErrorCode.NOT_FOUND)
        current = now()
        if activity.status != ActivityStatus.PUBLISHED.value:
            if activity.status == ActivityStatus.DRAFT.value:
                message = "活动尚未发布，无法报名"
            elif activity.status == ActivityStatus.CANCELLED.value:
                message = "活动已取消，无法报名"
            else:
                message = None
            raise AppError(ErrorCode.STATUS_CONFLICT, message)
        if current >= activity.end_time:
            raise AppError(ErrorCode.ACTIVITY_ENDED)

        reg = db.execute(
            select(Registration)
            .where(
                Registration.activity_id == activity_id,
                Registration.user_id == user_id,
            )
            .with_for_update()
        ).scalar_one_or_none()
        if reg is not None and reg.status == RegistrationStatus.REGISTERED.value:
            raise AppError(ErrorCode.ALREADY_REGISTERED)

        count = int(
            db.execute(
                select(func.count(Registration.id)).where(
                    Registration.activity_id == activity_id,
                    Registration.status == RegistrationStatus.REGISTERED.value,
                )
            ).scalar_one()
        )
        if count >= activity.capacity:
            raise AppError(ErrorCode.CAPACITY_FULL)

        if reg is not None:
            reg.status = RegistrationStatus.REGISTERED.value
            reg.registered_at = current
            reg.cancelled_at = None
            reg.updated_at = current
        else:
            reg = Registration(
                activity_id=activity_id,
                user_id=user_id,
                status=RegistrationStatus.REGISTERED.value,
                registered_at=current,
                cancelled_at=None,
                created_at=current,
                updated_at=current,
            )
            db.add(reg)
        db.commit()
        db.refresh(reg)
        return registration_to_dict(reg)
    except AppError:
        db.rollback()
        raise
    except IntegrityError as exc:
        db.rollback()
        raise AppError(ErrorCode.ALREADY_REGISTERED) from exc


def get_my_registration(db: Session, activity_id: int, user_id: int) -> dict[str, Any] | None:
    activity = db.get(Activity, activity_id)
    if activity is None or activity.status == ActivityStatus.DRAFT.value:
        raise AppError(ErrorCode.NOT_FOUND)
    reg = db.execute(
        select(Registration).where(
            Registration.activity_id == activity_id,
            Registration.user_id == user_id,
        )
    ).scalar_one_or_none()
    if reg is None:
        return None
    return registration_to_dict(reg)


def list_my_registrations(
    db: Session,
    user_id: int,
    page: int,
    page_size: int,
    status: str | None = None,
) -> dict[str, Any]:
    if status is not None and status not in {s.value for s in RegistrationStatus}:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：status 取值不合法")
    conditions = [Registration.user_id == user_id]
    if status is not None:
        conditions.append(Registration.status == status)
    total = int(db.execute(select(func.count(Registration.id)).where(*conditions)).scalar_one())
    rows = db.execute(
        select(Registration, Activity)
        .join(Activity, Activity.id == Registration.activity_id)
        .where(*conditions)
        .order_by(Registration.id.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    ).all()
    current = now()
    items = []
    for reg, activity in rows:
        items.append(
            {
                "id": reg.id,
                "status": reg.status,
                "registered_at": fmt(reg.registered_at),
                "cancelled_at": fmt(reg.cancelled_at),
                "activity": {
                    "id": activity.id,
                    "title": activity.title,
                    "location": activity.location,
                    "start_time": fmt(activity.start_time),
                    "end_time": fmt(activity.end_time),
                    "status": activity.status,
                    "is_ended": current >= activity.end_time,
                },
            }
        )
    return page_data(items, total, page, page_size)


def cancel_registration(db: Session, registration_id: int, user_id: int) -> None:
    try:
        reg = db.execute(
            select(Registration).where(Registration.id == registration_id).with_for_update()
        ).scalar_one_or_none()
        if reg is None:
            raise AppError(ErrorCode.NOT_FOUND)
        if reg.user_id != user_id:
            raise AppError(ErrorCode.FORBIDDEN)
        if reg.status != RegistrationStatus.REGISTERED.value:
            raise AppError(ErrorCode.STATUS_CONFLICT, "该报名已取消，无需重复操作")
        activity = db.get(Activity, reg.activity_id)
        current = now()
        if activity is not None and current >= activity.end_time:
            raise AppError(ErrorCode.ACTIVITY_ENDED)
        has_checkin = db.execute(
            select(Checkin.id).where(Checkin.registration_id == registration_id)
        ).scalar_one_or_none()
        if has_checkin is not None:
            raise AppError(ErrorCode.CANNOT_CANCEL_CHECKED_IN)
        reg.status = RegistrationStatus.CANCELLED.value
        reg.cancelled_at = current
        reg.updated_at = current
        db.commit()
    except AppError:
        db.rollback()
        raise
