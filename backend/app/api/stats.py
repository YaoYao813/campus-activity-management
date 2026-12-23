from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_admin
from app.core.response import success
from app.models.user import User
from app.services import stats_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/overview")
def overview(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(stats_service.get_overview_stats(db))


@router.get("/activities/{activity_id}")
def activity_stats(
    activity_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return success(stats_service.get_activity_stats(db, activity_id))
