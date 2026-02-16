"""
Readiness & Battery Router
===========================
Read-only endpoints for retrieving computed readiness scores,
body battery state, and combined dashboard data.
"""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.battery import BatteryState
from app.models.health_metric import DailyHealthMetric
from app.models.readiness import ReadinessScore
from app.models.user import User
from app.schemas.schemas import (
    BatteryOut,
    DashboardOut,
    HealthMetricOut,
    ReadinessComponentsOut,
    ReadinessHistoryOut,
    ReadinessOut,
)
from app.services.battery_service import battery_label
from app.services.readiness_engine import score_color, score_label

router = APIRouter(tags=["readiness"])


# ── Readiness ──────────────────────────────────────────────

@router.get("/readiness/today", response_model=ReadinessOut | None)
async def get_readiness_today(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get today's readiness score with component breakdown."""
    return await _get_readiness_for_date(db, user.id, date.today())


@router.get("/readiness/history", response_model=ReadinessHistoryOut)
async def get_readiness_history(
    days: int = Query(7, ge=1, le=90),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get readiness scores for the last N days."""
    start = date.today() - timedelta(days=days - 1)

    result = await db.execute(
        select(ReadinessScore)
        .where(
            ReadinessScore.user_id == user.id,
            ReadinessScore.date >= start,
        )
        .order_by(ReadinessScore.date.desc())
    )
    rows = result.scalars().all()

    day_list = [_readiness_to_out(r) for r in rows]

    avg_7d = None
    if day_list:
        avg_7d = round(sum(d.score for d in day_list) / len(day_list), 1)

    return ReadinessHistoryOut(days=day_list, average_7d=avg_7d)


# ── Battery ────────────────────────────────────────────────

@router.get("/battery/today", response_model=BatteryOut | None)
async def get_battery_today(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get today's body battery state."""
    result = await db.execute(
        select(BatteryState).where(
            BatteryState.user_id == user.id,
            BatteryState.date == date.today(),
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        return None

    return BatteryOut(
        date=row.date,
        battery_start=row.battery_start,
        battery_end=row.battery_end,
        recharge_amount=row.recharge_amount,
        drain_amount=row.drain_amount,
        label=battery_label(row.battery_end),
    )


# ── Dashboard (combined) ──────────────────────────────────

@router.get("/dashboard", response_model=DashboardOut)
async def get_dashboard(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Combined endpoint for the main dashboard screen.
    Returns today's readiness, battery, metrics, and 7-day history in one call.
    """
    today = date.today()

    # Readiness
    readiness = await _get_readiness_for_date(db, user.id, today)

    # Battery
    bat_result = await db.execute(
        select(BatteryState).where(
            BatteryState.user_id == user.id,
            BatteryState.date == today,
        )
    )
    bat_row = bat_result.scalar_one_or_none()
    battery = None
    if bat_row:
        battery = BatteryOut(
            date=bat_row.date,
            battery_start=bat_row.battery_start,
            battery_end=bat_row.battery_end,
            recharge_amount=bat_row.recharge_amount,
            drain_amount=bat_row.drain_amount,
            label=battery_label(bat_row.battery_end),
        )

    # Today's metrics
    met_result = await db.execute(
        select(DailyHealthMetric).where(
            DailyHealthMetric.user_id == user.id,
            DailyHealthMetric.date == today,
        )
    )
    met_row = met_result.scalar_one_or_none()
    metrics = HealthMetricOut.model_validate(met_row) if met_row else None

    # 7-day history
    start_7d = today - timedelta(days=6)
    hist_result = await db.execute(
        select(ReadinessScore)
        .where(
            ReadinessScore.user_id == user.id,
            ReadinessScore.date >= start_7d,
        )
        .order_by(ReadinessScore.date.desc())
    )
    history = [_readiness_to_out(r) for r in hist_result.scalars().all()]

    return DashboardOut(
        readiness=readiness,
        battery=battery,
        metrics=metrics,
        history=history,
    )


# ── Helpers ────────────────────────────────────────────────

async def _get_readiness_for_date(
    db: AsyncSession, user_id, target: date
) -> ReadinessOut | None:
    result = await db.execute(
        select(ReadinessScore).where(
            ReadinessScore.user_id == user_id,
            ReadinessScore.date == target,
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        return None
    return _readiness_to_out(row)


def _readiness_to_out(row: ReadinessScore) -> ReadinessOut:
    return ReadinessOut(
        date=row.date,
        score=row.score,
        raw_score=row.raw_score,
        components=ReadinessComponentsOut(
            sleep_recovery=row.sleep_recovery,
            baseline_bonus=row.baseline_bonus,
            activity_penalty=row.activity_penalty,
            stress_penalty=row.stress_penalty,
        ),
        label=score_label(row.score),
        color=score_color(row.score),
    )
