"""
Daily health metrics — raw data synced from Google Fit.
One row per user per day.
"""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, Float, Integer, String, ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DailyHealthMetric(Base):
    __tablename__ = "daily_health_metrics"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_user_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)

    # Activity
    steps: Mapped[int | None] = mapped_column(Integer)
    calories_burned: Mapped[float | None] = mapped_column(Float)
    active_minutes: Mapped[int | None] = mapped_column(Integer)

    # Heart rate
    resting_hr: Mapped[float | None] = mapped_column(Float)
    average_hr: Mapped[float | None] = mapped_column(Float)

    # Sleep
    sleep_minutes: Mapped[float | None] = mapped_column(Float)
    deep_sleep_pct: Mapped[float | None] = mapped_column(Float)   # 0.0–1.0
    rem_sleep_pct: Mapped[float | None] = mapped_column(Float)    # 0.0–1.0
    light_sleep_pct: Mapped[float | None] = mapped_column(Float)  # 0.0–1.0

    # Metadata
    data_quality: Mapped[str] = mapped_column(String(20), default="full")
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    raw_payload: Mapped[dict | None] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
