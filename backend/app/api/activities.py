from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_db, require_admin
from app.core.response import success
from app.models.user import User
from app.schemas.activity import ActivityUpsert
from app.services import activity_service

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("")
def list_activities(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    keyword: str | None = Query(None),
    status: str | None = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(
        activity_service.list_activities(db, user.role, page, page_size, keyword, status)
    )


@router.get("/{activity_id}")
def get_activity(
    activity_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(activity_service.get_activity(db, activity_id, user.role))


@router.post("")
def create_activity(
    data: ActivityUpsert,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(activity_service.create_activity(db, data, admin.id))


@router.put("/{activity_id}")
def update_activity(
    activity_id: int,
    data: ActivityUpsert,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(activity_service.update_activity(db, activity_id, data))


@router.delete("/{activity_id}")
def delete_activity(
    activity_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    activity_service.delete_activity(db, activity_id)
    return success(None)


@router.post("/{activity_id}/publish")
def publish_activity(
    activity_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(activity_service.publish_activity(db, activity_id))


@router.post("/{activity_id}/cancel")
def cancel_activity(
    activity_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(activity_service.cancel_activity(db, activity_id))
