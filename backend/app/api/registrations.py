from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_student
from app.core.response import success
from app.models.user import User
from app.services import registration_service

router = APIRouter(tags=["registrations"])


@router.post("/activities/{activity_id}/registrations")
def register_activity(
    activity_id: int,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return success(registration_service.register_activity(db, activity_id, student.id))


@router.get("/activities/{activity_id}/registrations/me")
def get_my_registration(
    activity_id: int,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return success(registration_service.get_my_registration(db, activity_id, student.id))


@router.get("/registrations/mine")
def list_my_registrations(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = Query(None),
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return success(
        registration_service.list_my_registrations(db, student.id, page, page_size, status)
    )


@router.delete("/registrations/{registration_id}")
def cancel_registration(
    registration_id: int,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    registration_service.cancel_registration(db, registration_id, student.id)
    return success(None)
