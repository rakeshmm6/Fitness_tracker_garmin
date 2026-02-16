"""
Body Battery state — tracks daily charge/drain cycle.
"""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, Float, ForeignKey, UniqueConstraint, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BatteryState(Base):
    __tablename__ = "battery_state"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="uq_battery_user_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[date] = mapped_column(Date, nullable=False)

    battery_start: Mapped[float] = mapped_column(Float, default=50.0)
    battery_end: Mapped[float] = mapped_column(Float, default=50.0)
    recharge_amount: Mapped[float] = mapped_column(Float, default=0.0)
    drain_amount: Mapped[float] = mapped_column(Float, default=0.0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
