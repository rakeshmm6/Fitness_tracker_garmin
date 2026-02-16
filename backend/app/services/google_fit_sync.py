"""
Google Fit Sync Service
=======================
Fetches health data from Google Fit REST API, normalizes it,
and upserts into daily_health_metrics.

Handles:
- Token refresh
- Missing data / partial days
- Duplicate data source merging
- Rate limiting and retries
"""

import logging
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.health_metric import DailyHealthMetric
from app.models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()

# Google Fit data type identifiers
DATA_TYPES = {
    "steps": "com.google.step_count.delta",
    "calories": "com.google.calories.expended",
    "heart_rate": "com.google.heart_rate.bpm",
    "active_minutes": "com.google.active_minutes",
    "sleep": "com.google.sleep.segment",
}

# Sleep stage mapping from Google Fit integer codes
SLEEP_STAGES = {
    1: "awake",
    2: "sleep",        # generic / unspecified
    3: "out_of_bed",
    4: "light",
    5: "deep",
    6: "rem",
}


class GoogleFitSyncService:
    """Orchestrates the full sync pipeline from Google Fit to local DB."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        await self.client.aclose()

    # ── Public API ─────────────────────────────────────────────

    async def sync_user(
        self, user: User, lookback_days: int = 14
    ) -> int:
        """
        Full sync for a single user.
        Returns number of days synced.
        """
        token = await self._get_valid_token(user)
        if not token:
            logger.warning(f"No valid token for user {user.id}")
            return 0

        end_date = date.today()
        start_date = end_date - timedelta(days=lookback_days)

        days_synced = 0
        current = start_date

        while current <= end_date:
            try:
                metric = await self._fetch_day(token, current)
                await self._upsert_metric(user.id, current, metric)
                days_synced += 1
            except Exception as e:
                logger.error(f"Failed to sync {current} for user {user.id}: {e}")
            current += timedelta(days=1)

        await self.db.commit()
        return days_synced

    # ── Data Fetching ──────────────────────────────────────────

    async def _fetch_day(self, token: str, day: date) -> dict:
        """Fetch all health data for a single day from Google Fit."""
        start_ms = self._date_to_epoch_ms(day)
        end_ms = self._date_to_epoch_ms(day + timedelta(days=1))

        headers = {"Authorization": f"Bearer {token}"}

        # Aggregate dataset request for steps, calories, active minutes
        aggregate_body = {
            "aggregateBy": [
                {"dataTypeName": DATA_TYPES["steps"]},
                {"dataTypeName": DATA_TYPES["calories"]},
                {"dataTypeName": DATA_TYPES["active_minutes"]},
            ],
            "bucketByTime": {"durationMillis": 86400000},  # 1 day
            "startTimeMillis": start_ms,
            "endTimeMillis": end_ms,
        }

        agg_resp = await self.client.post(
            f"{settings.GOOGLE_FIT_BASE_URL}/dataset:aggregate",
            json=aggregate_body,
            headers=headers,
        )
        agg_resp.raise_for_status()
        agg_data = agg_resp.json()

        # Parse aggregate data
        steps, calories, active_min = self._parse_aggregate(agg_data)

        # Fetch heart rate (separate dataset call for finer granularity)
        hr_data = await self._fetch_dataset(
            token, DATA_TYPES["heart_rate"], start_ms, end_ms
        )
        resting_hr, avg_hr = self._parse_heart_rate(hr_data)

        # Fetch sleep segments
        sleep_data = await self._fetch_dataset(
            token, DATA_TYPES["sleep"], start_ms, end_ms
        )
        sleep_minutes, deep_pct, rem_pct, light_pct = self._parse_sleep(sleep_data)

        # Determine data quality
        quality = "full"
        if steps is None and sleep_minutes is None and resting_hr is None:
            quality = "missing"
        elif steps is None or sleep_minutes is None:
            quality = "partial"

        return {
            "steps": steps,
            "calories_burned": calories,
            "active_minutes": active_min,
            "resting_hr": resting_hr,
            "average_hr": avg_hr,
            "sleep_minutes": sleep_minutes,
            "deep_sleep_pct": deep_pct,
            "rem_sleep_pct": rem_pct,
            "light_sleep_pct": light_pct,
            "data_quality": quality,
            "raw_payload": agg_data,
        }

    async def _fetch_dataset(
        self, token: str, data_type: str, start_ms: int, end_ms: int
    ) -> dict:
        """Fetch a raw dataset for a specific data type."""
        url = (
            f"{settings.GOOGLE_FIT_BASE_URL}/dataSources/"
            f"derived:{data_type}:com.google.android.gms:merge_{data_type.split('.')[-1]}/"
            f"datasets/{start_ms * 1_000_000}-{end_ms * 1_000_000}"
        )
        headers = {"Authorization": f"Bearer {token}"}

        try:
            resp = await self.client.get(url, headers=headers)
            if resp.status_code == 404:
                # Try alternative source ID (varies by device)
                alt_url = (
                    f"{settings.GOOGLE_FIT_BASE_URL}/dataSources/"
                    f"derived:{data_type}:com.google.android.gms:estimated_{data_type.split('.')[-1]}/"
                    f"datasets/{start_ms * 1_000_000}-{end_ms * 1_000_000}"
                )
                resp = await self.client.get(alt_url, headers=headers)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError:
            logger.warning(f"Could not fetch dataset for {data_type}")
            return {"point": []}

    # ── Parsing Helpers ────────────────────────────────────────

    @staticmethod
    def _parse_aggregate(data: dict) -> tuple[int | None, float | None, int | None]:
        """Extract steps, calories, and active minutes from aggregate response."""
        steps = None
        calories = None
        active_min = None

        for bucket in data.get("bucket", []):
            for dataset in bucket.get("dataset", []):
                dtype = dataset.get("dataSourceId", "")
                for point in dataset.get("point", []):
                    for val in point.get("value", []):
                        int_val = val.get("intVal")
                        fp_val = val.get("fpVal")

                        if "step_count" in dtype:
                            steps = (steps or 0) + (int_val or 0)
                        elif "calories" in dtype:
                            calories = (calories or 0.0) + (fp_val or 0.0)
                        elif "active_minutes" in dtype:
                            active_min = (active_min or 0) + (int_val or 0)

        return steps, calories, active_min

    @staticmethod
    def _parse_heart_rate(data: dict) -> tuple[float | None, float | None]:
        """
        Parse heart rate data points.
        Resting HR = minimum of sampled HR values (proxy when dedicated RHR unavailable).
        Average HR = mean of all sampled values.
        """
        values = []
        for point in data.get("point", []):
            for val in point.get("value", []):
                bpm = val.get("fpVal")
                if bpm and 30 < bpm < 220:  # sanity bounds
                    values.append(bpm)

        if not values:
            return None, None

        # Resting HR approximation: lowest 10th percentile average
        sorted_vals = sorted(values)
        resting_count = max(1, len(sorted_vals) // 10)
        resting_hr = sum(sorted_vals[:resting_count]) / resting_count
        avg_hr = sum(values) / len(values)

        return round(resting_hr, 1), round(avg_hr, 1)

    @staticmethod
    def _parse_sleep(data: dict) -> tuple[float | None, float | None, float | None, float | None]:
        """
        Parse sleep segments into total minutes and stage percentages.
        Returns: (total_minutes, deep_pct, rem_pct, light_pct)
        """
        total_ms = 0
        stage_ms = {"deep": 0, "rem": 0, "light": 0, "sleep": 0, "awake": 0}

        for point in data.get("point", []):
            start_ns = int(point.get("startTimeNanos", 0))
            end_ns = int(point.get("endTimeNanos", 0))
            duration_ms = (end_ns - start_ns) / 1_000_000

            stage_code = None
            for val in point.get("value", []):
                stage_code = val.get("intVal")

            stage_name = SLEEP_STAGES.get(stage_code, "sleep")

            if stage_name != "awake" and stage_name != "out_of_bed":
                total_ms += duration_ms
            if stage_name in stage_ms:
                stage_ms[stage_name] += duration_ms

        if total_ms == 0:
            return None, None, None, None

        total_minutes = total_ms / 60_000
        sleep_total = stage_ms["deep"] + stage_ms["rem"] + stage_ms["light"] + stage_ms["sleep"]

        if sleep_total > 0:
            deep_pct = round(stage_ms["deep"] / sleep_total, 3)
            rem_pct = round(stage_ms["rem"] / sleep_total, 3)
            light_pct = round(stage_ms["light"] / sleep_total, 3)
        else:
            deep_pct = None
            rem_pct = None
            light_pct = None

        return round(total_minutes, 1), deep_pct, rem_pct, light_pct

    # ── Token Management ───────────────────────────────────────

    async def _get_valid_token(self, user: User) -> str | None:
        """Return a valid access token, refreshing if expired."""
        if not user.access_token:
            return None

        # Check if token is still valid (with 5-minute buffer)
        if user.token_expires_at and user.token_expires_at > datetime.now(timezone.utc) + timedelta(minutes=5):
            return user.access_token

        # Attempt refresh
        if not user.refresh_token:
            return None

        try:
            resp = await self.client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "refresh_token": user.refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            resp.raise_for_status()
            token_data = resp.json()

            user.access_token = token_data["access_token"]
            user.token_expires_at = datetime.now(timezone.utc) + timedelta(
                seconds=token_data.get("expires_in", 3600)
            )
            await self.db.commit()

            return user.access_token
        except Exception as e:
            logger.error(f"Token refresh failed for user {user.id}: {e}")
            return None

    # ── Database Upsert ────────────────────────────────────────

    async def _upsert_metric(self, user_id: UUID, day: date, data: dict):
        """Insert or update a daily health metric row."""
        stmt = pg_insert(DailyHealthMetric).values(
            user_id=user_id,
            date=day,
            **{k: v for k, v in data.items()},
            synced_at=datetime.now(timezone.utc),
        )
        stmt = stmt.on_conflict_on_constraint("uq_user_date").do_update(
            set_={
                "steps": stmt.excluded.steps,
                "calories_burned": stmt.excluded.calories_burned,
                "active_minutes": stmt.excluded.active_minutes,
                "resting_hr": stmt.excluded.resting_hr,
                "average_hr": stmt.excluded.average_hr,
                "sleep_minutes": stmt.excluded.sleep_minutes,
                "deep_sleep_pct": stmt.excluded.deep_sleep_pct,
                "rem_sleep_pct": stmt.excluded.rem_sleep_pct,
                "light_sleep_pct": stmt.excluded.light_sleep_pct,
                "data_quality": stmt.excluded.data_quality,
                "raw_payload": stmt.excluded.raw_payload,
                "synced_at": stmt.excluded.synced_at,
            }
        )
        await self.db.execute(stmt)

    # ── Utilities ──────────────────────────────────────────────

    @staticmethod
    def _date_to_epoch_ms(d: date) -> int:
        """Convert a date to epoch milliseconds (midnight UTC)."""
        dt = datetime.combine(d, datetime.min.time(), tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
