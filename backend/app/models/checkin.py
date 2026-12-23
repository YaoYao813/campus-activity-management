from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import now
from app.db.base import Base, BigIntId


class Checkin(Base):
    __tablename__ = "checkins"
    __table_args__ = (
        UniqueConstraint("registration_id", name="uk_checkins_registration"),
        Index("idx_checkins_operator", "operator_id"),
    )

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True, autoincrement=True)
    registration_id: Mapped[int] = mapped_column(
        BigIntId,
        ForeignKey("registrations.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    operator_id: Mapped[int] = mapped_column(
        BigIntId,
        ForeignKey("users.id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    checkin_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now)
