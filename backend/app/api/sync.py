"""
Sync Router
===========
Triggers Google Fit data synchronization and score recomputation.
Called on app open and can be triggered manually.
"""

import logging
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.schemas import SyncRequest, SyncResponse
from app.services.battery_service import BatteryService
from app.services.google_fit_sync import GoogleFitSyncService
from app.services.readiness_engine import ReadinessEngine

logger = logging.getLogger(__name__)
settings = get_settings()
router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/google-fit", response_model=SyncResponse)
async def sync_google_fit(
    body: SyncRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Sync health data from Google Fit and recompute scores.

    Pipeline:
    1. Fetch raw data from Google Fit (last N days)
    2. Upsert into daily_health_metrics
    3. Recompute readiness scores (with EMA chain)
    4. Recompute body battery (with carry-forward chain)
    """
    lookback = body.lookback_days if body else settings.SYNC_LOOKBACK_DAYS

    # Step 1+2: Sync raw data
    sync_service = GoogleFitSyncService(db)
    try:
        days_synced = await sync_service.sync_user(user, lookback_days=lookback)
    finally:
        await sync_service.close()

    if days_synced == 0:
        return SyncResponse(
            status="warning",
            days_synced=0,
            message="No data synced. Check Google Fit permissions.",
        )

    # Step 3: Recompute readiness (chronological order for EMA)
    engine = ReadinessEngine(db)
    start_date = date.today() - timedelta(days=lookback)
    await engine.compute_range(user.id, start_date, date.today())

    # Step 4: Recompute battery (chronological order for carry-forward)
    battery = BatteryService(db)
    await battery.compute_range(user.id, start_date, date.today())

    return SyncResponse(
        status="success",
        days_synced=days_synced,
        message=f"Synced {days_synced} days and recomputed scores.",
    )
