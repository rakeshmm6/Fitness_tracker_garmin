"""
Computed readiness scores — one row per user per day.
Stores both the raw and EMA-smoothed scores plus component breakdown.
"""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, Float, ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ReadinessScore(Base):
    __tablename__ = "readiness_scores"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_readiness_user_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)

    # Final output
    score: Mapped[float] = mapped_column(Float, nullable=False)       # 0–100 (after EMA)
    raw_score: Mapped[float] = mapped_column(Float, nullable=False)   # 0–100 (before EMA)

    # Component breakdown
    sleep_recovery: Mapped[float] = mapped_column(Float, default=0)
    baseline_bonus: Mapped[float] = mapped_column(Float, default=0)
    activity_penalty: Mapped[float] = mapped_column(Float, default=0)
    stress_penalty: Mapped[float] = mapped_column(Float, default=0)

    # Baselines used (for audit trail)
    baseline_rhr_7d: Mapped[float | None] = mapped_column(Float)
    baseline_sleep_7d: Mapped[float | None] = mapped_column(Float)
    baseline_steps_14d: Mapped[float | None] = mapped_column(Float)
    baseline_cal_14d: Mapped[float | None] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
