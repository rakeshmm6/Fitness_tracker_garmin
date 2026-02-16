"""
Background Worker
=================
Runs periodic jobs using APScheduler:
- Daily Google Fit sync for all users
- Score recomputation

Integrates with FastAPI lifespan events.
"""

import logging
from datetime import date, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import async_session_factory
from app.models.user import User
from app.services.battery_service import BatteryService
from app.services.google_fit_sync import GoogleFitSyncService
from app.services.readiness_engine import ReadinessEngine

logger = logging.getLogger(__name__)
settings = get_settings()

scheduler = AsyncIOScheduler()


async def daily_sync_all_users():
    """
    Background job: sync all users' Google Fit data and recompute scores.
    Runs once every 24 hours.
    """
    logger.info("Starting daily background sync for all users")

    async with async_session_factory() as db:
        # Fetch all users with valid refresh tokens
        result = await db.execute(
            select(User).where(User.refresh_token.isnot(None))
        )
        users = result.scalars().all()

        for user in users:
            try:
                # Sync Google Fit data
                sync_service = GoogleFitSyncService(db)
                days_synced = await sync_service.sync_user(
                    user, lookback_days=settings.SYNC_LOOKBACK_DAYS
                )
                await sync_service.close()

                if days_synced > 0:
                    # Recompute scores
                    start = date.today() - timedelta(days=settings.SYNC_LOOKBACK_DAYS)
                    engine = ReadinessEngine(db)
                    await engine.compute_range(user.id, start, date.today())

                    battery = BatteryService(db)
                    await battery.compute_range(user.id, start, date.today())

                logger.info(f"Synced {days_synced} days for user {user.id}")

            except Exception as e:
                logger.error(f"Background sync failed for user {user.id}: {e}")

    logger.info("Daily background sync complete")


def start_scheduler():
    """Configure and start the background scheduler."""
    scheduler.add_job(
        daily_sync_all_users,
        trigger="interval",
        hours=settings.BACKGROUND_SYNC_INTERVAL_HOURS,
        id="daily_sync",
        replace_existing=True,
        misfire_grace_time=3600,
    )
    scheduler.start()
    logger.info("Background scheduler started")


def stop_scheduler():
    """Gracefully shut down the scheduler."""
    scheduler.shutdown(wait=False)
    logger.info("Background scheduler stopped")
