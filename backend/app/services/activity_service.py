from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import ActivityStatus, ErrorCode, UserRole
from app.core.exceptions import AppError
from app.core.response import page_data
from app.core.time import fmt, now
from app.models.activity import Activity
from app.models.registration import Registration
from app.schemas.activity import ActivityUpsert


def escape_like(keyword: str) -> str:
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _count_registered(db: Session, activity_id: int) -> int:
    return int(
        db.execute(
            select(func.count(Registration.id)).where(
                Registration.activity_id == activity_id,
                Registration.status == "registered",
            )
        ).scalar_one()
    )


def _is_ended(activity: Activity, current=None) -> bool:
    current = current or now()
    return current >= activity.end_time


def activity_to_list_item(
    activity: Activity, registered_count: int, current=None
) -> dict[str, Any]:
    return {
        "id": activity.id,
        "title": activity.title,
        "location": activity.location,
        "start_time": fmt(activity.start_time),
        "end_time": fmt(activity.end_time),
        "capacity": activity.capacity,
        "registered_count": registered_count,
        "remaining_slots": max(activity.capacity - registered_count, 0),
        "status": activity.status,
        "is_ended": _is_ended(activity, current),
        "created_at": fmt(activity.created_at),
    }


def activity_to_detail(activity: Activity, registered_count: int, current=None) -> dict[str, Any]:
    data = activity_to_list_item(activity, registered_count, current)
    data["description"] = activity.description
    data["updated_at"] = fmt(activity.updated_at)
    return data


def _detail(db: Session, activity: Activity) -> dict[str, Any]:
    return activity_to_detail(activity, _count_registered(db, activity.id))


def _get_or_404(db: Session, activity_id: int) -> Activity:
    activity = db.get(Activity, activity_id)
    if activity is None:
        raise AppError(ErrorCode.NOT_FOUND)
    return activity


def list_activities(
    db: Session,
    user_role: str,
    page: int,
    page_size: int,
    keyword: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    if status is not None and status not in {s.value for s in ActivityStatus}:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：status 取值不合法")
    if user_role == UserRole.STUDENT.value and status == ActivityStatus.DRAFT.value:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：学生不能按草稿筛选")
    if keyword is not None and len(keyword) > 50:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：keyword 不能超过 50 个字符")

    conditions = []
    if user_role == UserRole.STUDENT.value:
        conditions.append(
            Activity.status.in_([ActivityStatus.PUBLISHED.value, ActivityStatus.CANCELLED.value])
        )
    elif status is not None:
        conditions.append(Activity.status == status)
    if keyword:
        kw = escape_like(keyword.strip())
        if kw:
            conditions.append(Activity.title.ilike(f"%{kw}%", escape="\\"))

    total = int(db.execute(select(func.count(Activity.id)).where(*conditions)).scalar_one())
    activities = (
        db.execute(
            select(Activity)
            .where(*conditions)
            .order_by(Activity.created_at.desc(), Activity.id.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        .scalars()
        .all()
    )

    ids = [a.id for a in activities]
    counts: dict[int, int] = {}
    if ids:
        rows = db.execute(
            select(Registration.activity_id, func.count(Registration.id))
            .where(
                Registration.activity_id.in_(ids),
                Registration.status == "registered",
            )
            .group_by(Registration.activity_id)
        ).all()
        counts = {int(aid): int(cnt) for aid, cnt in rows}

    current = now()
    items = [activity_to_list_item(a, counts.get(a.id, 0), current) for a in activities]
    return page_data(items, total, page, page_size)


def get_activity(db: Session, activity_id: int, user_role: str) -> dict[str, Any]:
    activity = _get_or_404(db, activity_id)
    if user_role == UserRole.STUDENT.value and activity.status == ActivityStatus.DRAFT.value:
        raise AppError(ErrorCode.NOT_FOUND)
    return _detail(db, activity)


def create_activity(db: Session, data: ActivityUpsert, admin_id: int) -> dict[str, Any]:
    current = now()
    if data.parsed_start() <= current:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：开始时间必须晚于当前时间")
    activity = Activity(
        title=data.title,
        description=data.description,
        location=data.location,
        start_time=data.parsed_start(),
        end_time=data.parsed_end(),
        capacity=data.capacity,
        status=ActivityStatus.DRAFT.value,
        created_by=admin_id,
        created_at=current,
        updated_at=current,
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return _detail(db, activity)


def update_activity(db: Session, activity_id: int, data: ActivityUpsert) -> dict[str, Any]:
    activity = _get_or_404(db, activity_id)
    current = now()
    if activity.status == ActivityStatus.CANCELLED.value or _is_ended(activity, current):
        raise AppError(ErrorCode.STATUS_CONFLICT)

    new_start = data.parsed_start()
    new_end = data.parsed_end()
    if new_end <= new_start:
        raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：结束时间必须晚于开始时间")

    if activity.status == ActivityStatus.DRAFT.value:
        if new_start <= current:
            raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：开始时间必须晚于当前时间")
    else:  # published
        if new_start != activity.start_time:
            raise AppError(ErrorCode.BAD_REQUEST, "已发布活动不可修改开始时间")
        if new_end <= current:
            raise AppError(ErrorCode.BAD_REQUEST, "参数校验失败：结束时间必须晚于当前时间")
        registered_count = _count_registered(db, activity.id)
        if data.capacity < registered_count:
            raise AppError(ErrorCode.CAPACITY_TOO_SMALL)

    activity.title = data.title
    activity.description = data.description
    activity.location = data.location
    activity.start_time = new_start
    activity.end_time = new_end
    activity.capacity = data.capacity
    activity.updated_at = current
    db.commit()
    db.refresh(activity)
    return _detail(db, activity)


def delete_activity(db: Session, activity_id: int) -> None:
    activity = _get_or_404(db, activity_id)
    if activity.status != ActivityStatus.DRAFT.value:
        raise AppError(ErrorCode.STATUS_CONFLICT)
    reg_count = int(
        db.execute(
            select(func.count(Registration.id)).where(Registration.activity_id == activity_id)
        ).scalar_one()
    )
    if reg_count > 0:
        raise AppError(ErrorCode.ACTIVITY_HAS_REGISTRATIONS)
    db.delete(activity)
    db.commit()


def publish_activity(db: Session, activity_id: int) -> dict[str, Any]:
    activity = _get_or_404(db, activity_id)
    current = now()
    if activity.status != ActivityStatus.DRAFT.value:
        raise AppError(ErrorCode.STATUS_CONFLICT)
    if activity.start_time <= current:
        raise AppError(ErrorCode.STATUS_CONFLICT, "活动开始时间必须晚于当前时间，无法发布")
    activity.status = ActivityStatus.PUBLISHED.value
    activity.updated_at = current
    db.commit()
    db.refresh(activity)
    return _detail(db, activity)


def cancel_activity(db: Session, activity_id: int) -> dict[str, Any]:
    activity = _get_or_404(db, activity_id)
    current = now()
    if activity.status == ActivityStatus.CANCELLED.value or _is_ended(activity, current):
        raise AppError(ErrorCode.STATUS_CONFLICT)
    activity.status = ActivityStatus.CANCELLED.value
    activity.updated_at = current
    db.commit()
    db.refresh(activity)
    return _detail(db, activity)
