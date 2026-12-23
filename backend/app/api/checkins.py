from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_admin
from app.core.response import success
from app.models.user import User
from app.services import checkin_service

router = APIRouter(tags=["checkins"])


class CheckinCreate(BaseModel):
    registration_id: int

    @field_validator("registration_id", mode="before")
    @classmethod
    def validate_id(cls, v: object) -> int:
        if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
            raise ValueError("registration_id 必须为正整数")
        return v


@router.get("/activities/{activity_id}/registrations")
def list_roster(
    activity_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    keyword: str | None = Query(None),
    checkin_status: str = Query("all"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(
        checkin_service.list_roster(db, activity_id, page, page_size, keyword, checkin_status)
    )


@router.post("/checkins")
def create_checkin(
    data: CheckinCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(checkin_service.create_checkin(db, data.registration_id, admin.id))
