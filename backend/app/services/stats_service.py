from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import ActivityStatus, ErrorCode, RegistrationStatus
from app.core.exceptions import AppError
from app.models.activity import Activity
from app.models.checkin import Checkin
from app.models.registration import Registration


def _rate(checked_in: int, registered: int) -> float:
    if registered <= 0:
        return 0.0
    return round(checked_in * 100.0 / registered, 2)


def _count_status(db: Session, activity_id: int, status: str) -> int:
    return int(
        db.execute(
            select(func.count(Registration.id)).where(
                Registration.activity_id == activity_id,
                Registration.status == status,
            )
        ).scalar_one()
    )


def _checked_in_count(db: Session, activity_id: int) -> int:
    return int(
        db.execute(
            select(func.count(Checkin.id))
            .join(Registration, Registration.id == Checkin.registration_id)
            .where(
                Registration.activity_id == activity_id,
                Registration.status == RegistrationStatus.REGISTERED.value,
            )
        ).scalar_one()
    )


def get_activity_stats(db: Session, activity_id: int) -> dict[str, Any]:
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise AppError(ErrorCode.NOT_FOUND)
    registered = _count_status(db, activity_id, RegistrationStatus.REGISTERED.value)
    cancelled = _count_status(db, activity_id, RegistrationStatus.CANCELLED.value)
    checked_in = _checked_in_count(db, activity_id)
    return {
        "activity_id": activity.id,
        "title": activity.title,
        "status": activity.status,
        "capacity": activity.capacity,
        "registered_count": registered,
        "cancelled_count": cancelled,
        "checked_in_count": checked_in,
        "not_checked_in_count": registered - checked_in,
        "checkin_rate": _rate(checked_in, registered),
    }


def get_overview_stats(db: Session) -> dict[str, Any]:
    status_rows = db.execute(
        select(Activity.status, func.count(Activity.id)).group_by(Activity.status)
    ).all()
    status_counts = {str(status): int(cnt) for status, cnt in status_rows}
    activity_total = sum(status_counts.values())

    registration_total = int(
        db.execute(
            select(func.count(Registration.id)).where(
                Registration.status == RegistrationStatus.REGISTERED.value
            )
        ).scalar_one()
    )
    checkin_total = int(db.execute(select(func.count(Checkin.id))).scalar_one())

    recent = (
        db.execute(
            select(Activity)
            .where(Activity.status != ActivityStatus.DRAFT.value)
            .order_by(Activity.created_at.desc(), Activity.id.desc())
            .limit(5)
        )
        .scalars()
        .all()
    )
    top: list[dict[str, Any]] = []
    for activity in recent:
        registered = _count_status(db, activity.id, RegistrationStatus.REGISTERED.value)
        checked_in = _checked_in_count(db, activity.id)
        top.append(
            {
                "activity_id": activity.id,
                "title": activity.title,
                "status": activity.status,
                "capacity": activity.capacity,
                "registered_count": registered,
                "checked_in_count": checked_in,
                "checkin_rate": _rate(checked_in, registered),
            }
        )
    top.sort(key=lambda item: (-item["registered_count"], item["activity_id"]))

    return {
        "activity_total": activity_total,
        "draft_count": status_counts.get(ActivityStatus.DRAFT.value, 0),
        "published_count": status_counts.get(ActivityStatus.PUBLISHED.value, 0),
        "cancelled_count": status_counts.get(ActivityStatus.CANCELLED.value, 0),
        "registration_total": registration_total,
        "checkin_total": checkin_total,
        "overall_checkin_rate": _rate(checkin_total, registration_total),
        "top_activities": top,
    }
