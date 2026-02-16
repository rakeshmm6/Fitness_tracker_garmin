"""
Body Battery Service
====================
Simulates a continuous energy model inspired by Garmin Body Battery.

Model:
    Battery recharges during sleep:  +SleepMinutes × 0.09
    Battery drains during activity:  -CaloriesBurned × 0.025
    Clamped to [0, 100]

The battery carries forward from the previous day's end value,
creating a smooth continuous feel across days.
"""

import logging
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.battery import BatteryState
from app.models.health_metric import DailyHealthMetric

logger = logging.getLogger(__name__)

# ── Constants ──────────────────────────────────────────────
RECHARGE_RATE = 0.09      # battery units per minute of sleep
DRAIN_RATE = 0.025        # battery units per kcal burned
DEFAULT_BATTERY = 50.0    # starting battery for new users
MIN_BATTERY = 0.0
MAX_BATTERY = 100.0


class BatteryService:
    """Computes and persists daily body battery states."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def compute_for_date(
        self, user_id: UUID, target: date
    ) -> dict:
        """
        Compute battery state for a single day.
        Returns dict with battery_start, battery_end, recharge, drain.
        """
        # 1. Get previous day's ending battery
        battery_start = await self._get_previous_end(user_id, target)

        # 2. Get today's metrics
        metric = await self._get_metric(user_id, target)

        if not metric:
            # No data: assume slow natural drain
            return await self._upsert_battery(
                user_id, target, battery_start, battery_start, 0.0, 0.0
            )

        # 3. Compute recharge (sleep) and drain (activity)
        sleep_min = metric.sleep_minutes or 0.0
        calories = metric.calories_burned or 0.0

        recharge = sleep_min * RECHARGE_RATE
        drain = calories * DRAIN_RATE

        # 4. Apply: recharge first (overnight), then drain (daytime)
        after_recharge = min(battery_start + recharge, MAX_BATTERY)
        battery_end = max(after_recharge - drain, MIN_BATTERY)
        battery_end = min(battery_end, MAX_BATTERY)

        # 5. Persist
        return await self._upsert_battery(
            user_id, target, battery_start, battery_end, recharge, drain
        )

    async def compute_range(
        self, user_id: UUID, start: date, end: date
    ) -> list[dict]:
        """Compute battery for a range, chaining end → start across days."""
        results = []
        current = start
        while current <= end:
            result = await self.compute_for_date(user_id, current)
            results.append(result)
            current += timedelta(days=1)
        return results

    # ── Helpers ────────────────────────────────────────────

    async def _get_previous_end(self, user_id: UUID, target: date) -> float:
        """Get the previous day's ending battery level."""
        yesterday = target - timedelta(days=1)
        result = await self.db.execute(
            select(BatteryState.battery_end).where(
                BatteryState.user_id == user_id,
                BatteryState.date == yesterday,
            )
        )
        val = result.scalar_one_or_none()
        return val if val is not None else DEFAULT_BATTERY

    async def _get_metric(
        self, user_id: UUID, target: date
    ) -> DailyHealthMetric | None:
        result = await self.db.execute(
            select(DailyHealthMetric).where(
                DailyHealthMetric.user_id == user_id,
                DailyHealthMetric.date == target,
            )
        )
        return result.scalar_one_or_none()

    async def _upsert_battery(
        self,
        user_id: UUID,
        target: date,
        start: float,
        end: float,
        recharge: float,
        drain: float,
    ) -> dict:
        """Insert or update battery state."""
        data = {
            "battery_start": round(start, 1),
            "battery_end": round(end, 1),
            "recharge_amount": round(recharge, 1),
            "drain_amount": round(drain, 1),
        }

        stmt = pg_insert(BatteryState).values(
            user_id=user_id, date=target, **data
        )
        stmt = stmt.on_conflict_on_constraint("uq_battery_user_date").do_update(
            set_=data
        )
        await self.db.execute(stmt)
        await self.db.commit()

        return {"date": target, **data}


def battery_label(battery_end: float) -> str:
    """Human-friendly label for battery level."""
    if battery_end >= 75:
        return "Fully Charged"
    elif battery_end >= 50:
        return "Good"
    elif battery_end >= 25:
        return "Low"
    else:
        return "Depleted"
