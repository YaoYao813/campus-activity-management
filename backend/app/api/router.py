from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import activities, auth, checkins, registrations, stats
from app.core.deps import get_db
from app.core.exceptions import AppError
from app.core.response import success

api_router = APIRouter()


@api_router.get("/health", tags=["health"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise AppError(50001) from exc
    return success({"status": "ok", "database": "ok"})


api_router.include_router(auth.router)
api_router.include_router(activities.router)
api_router.include_router(registrations.router)
api_router.include_router(checkins.router)
api_router.include_router(stats.router)
