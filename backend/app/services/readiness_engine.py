"""
Readiness Score Engine
======================
Implements the tuned readiness algorithm:

    Readiness = 100
        + Sleep Recovery (0–45)
        + Baseline Bonus (0–10)
        - Activity Load Penalty (0–30)
        - Stress Penalty (0–15)

Then applies EMA smoothing for psychological consistency:
    Final = 0.65 × Today + 0.35 × Yesterday

All parameters are exposed as constants for easy tuning.
"""

import logging
from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.health_metric import DailyHealthMetric
from app.models.readiness import ReadinessScore

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════
# ALGORITHM CONSTANTS (tune these)
# ═══════════════════════════════════════════════════════════

BASE_SCORE = 100

# Sleep Recovery
IDEAL_SLEEP_MINUTES = 480.0         # 8 hours
SLEEP_DURATION_MAX_SCORE = 35.0
DEEP_SLEEP_THRESHOLD = 0.15         # 15%
DEEP_SLEEP_BONUS = 5.0
REM_SLEEP_THRESHOLD = 0.20          # 20%
REM_SLEEP_BONUS = 5.0
SLEEP_RECOVERY_CAP = 45.0

# Baseline Bonus
BASELINE_SLEEP_BONUS = 5.0
BASELINE_STEPS_BONUS = 5.0

# Activity Load Penalty tiers
LOAD_TIERS = [
    (0.8, 0),    # ≤ 0.8 → no penalty
    (1.2, 10),   # 0.8–1.2 → moderate
    (1.5, 20),   # 1.2–1.5 → heavy
    (float("inf"), 30),  # > 1.5 → extreme
]

# Stress Penalty tiers (based on RHR delta)
STRESS_TIERS = [
    (0, 0),       # ≤ 0 bpm → no penalty
    (2, 3),       # +1–2 → mild
    (5, 7),       # +3–5 → moderate
    (8, 11),      # +6–8 → elevated
    (float("inf"), 15),  # > 8 → high
]

# EMA smoothing
EMA_TODAY_WEIGHT = 0.65
EMA_YESTERDAY_WEIGHT = 0.35

# Default score when insufficient data
DEFAULT_SCORE = 70.0


# ═══════════════════════════════════════════════════════════
# DATA CLASSES
# ═══════════════════════════════════════════════════════════

@dataclass
class Baselines:
    """Rolling baseline values computed from historical data."""
    rhr_7d: float | None = None
    sleep_7d: float | None = None
    steps_14d: float | None = None
    calories_14d: float | None = None


@dataclass
class ScoreComponents:
    """Breakdown of score components for transparency."""
    sleep_recovery: float = 0.0
    baseline_bonus: float = 0.0
    activity_penalty: float = 0.0
    stress_penalty: float = 0.0
    raw_score: float = DEFAULT_SCORE
    smoothed_score: float = DEFAULT_SCORE


# ═══════════════════════════════════════════════════════════
# READINESS ENGINE
# ═══════════════════════════════════════════════════════════

class ReadinessEngine:
    """
    Computes and persists readiness scores for a user.

    Usage:
        engine = ReadinessEngine(db)
        score = await engine.compute_for_date(user_id, target_date)
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # ── Public API ─────────────────────────────────────────

    async def compute_for_date(
        self, user_id: UUID, target: date
    ) -> ScoreComponents:
        """
        Compute readiness for a specific date.
        Fetches baselines, today's metrics, and yesterday's score for EMA.
        """
        # 1. Get today's metrics
        today_metric = await self._get_metric(user_id, target)
        if not today_metric:
            logger.info(f"No metrics for {user_id} on {target}, using default")
            return ScoreComponents()

        # 2. Compute baselines
        baselines = await self._compute_baselines(user_id, target)

        # 3. Compute raw components
        components = self._compute_components(today_metric, baselines)

        # 4. Apply EMA smoothing
        yesterday_score = await self._get_previous_score(user_id, target)
        components.smoothed_score = self._apply_ema(
            components.raw_score, yesterday_score
        )

        # 5. Persist
        await self._upsert_score(user_id, target, components, baselines)

        return components

    async def compute_range(
        self, user_id: UUID, start: date, end: date
    ) -> list[ScoreComponents]:
        """Compute scores for a date range, in chronological order (for EMA chain)."""
        results = []
        current = start
        while current <= end:
            result = await self.compute_for_date(user_id, current)
            results.append(result)
            current += timedelta(days=1)
        return results

    # ── Score Computation ──────────────────────────────────

    @staticmethod
    def _compute_components(
        metric: DailyHealthMetric, baselines: Baselines
    ) -> ScoreComponents:
        """Pure function: compute all score components from metrics + baselines."""
        comp = ScoreComponents()

        # ── Sleep Recovery (0–45) ──────────────────────────
        sleep_min = metric.sleep_minutes or 0.0
        duration_score = min(
            (sleep_min / IDEAL_SLEEP_MINUTES) * SLEEP_DURATION_MAX_SCORE,
            SLEEP_DURATION_MAX_SCORE,
        )
        duration_score = max(duration_score, 0.0)

        quality_bonus = 0.0
        if metric.deep_sleep_pct is not None and metric.deep_sleep_pct >= DEEP_SLEEP_THRESHOLD:
            quality_bonus += DEEP_SLEEP_BONUS
        if metric.rem_sleep_pct is not None and metric.rem_sleep_pct >= REM_SLEEP_THRESHOLD:
            quality_bonus += REM_SLEEP_BONUS

        comp.sleep_recovery = min(duration_score + quality_bonus, SLEEP_RECOVERY_CAP)

        # ── Baseline Bonus (0–10) ─────────────────────────
        bonus = 0.0
        if baselines.sleep_7d and sleep_min >= baselines.sleep_7d:
            bonus += BASELINE_SLEEP_BONUS
        if baselines.steps_14d and (metric.steps or 0) <= baselines.steps_14d:
            bonus += BASELINE_STEPS_BONUS
        comp.baseline_bonus = bonus

        # ── Activity Load Penalty (0–30) ───────────────────
        steps_ratio = 0.0
        cal_ratio = 0.0

        if baselines.steps_14d and baselines.steps_14d > 0:
            steps_ratio = (metric.steps or 0) / baselines.steps_14d
        if baselines.calories_14d and baselines.calories_14d > 0:
            cal_ratio = (metric.calories_burned or 0) / baselines.calories_14d

        load_ratio = 0.6 * steps_ratio + 0.4 * cal_ratio
        comp.activity_penalty = ReadinessEngine._tier_lookup(load_ratio, LOAD_TIERS)

        # ── Stress Penalty (0–15) ──────────────────────────
        if metric.resting_hr and baselines.rhr_7d:
            rhr_delta = metric.resting_hr - baselines.rhr_7d
            comp.stress_penalty = ReadinessEngine._tier_lookup(rhr_delta, STRESS_TIERS)

        # ── Raw Score ──────────────────────────────────────
        raw = (
            BASE_SCORE
            + comp.sleep_recovery
            + comp.baseline_bonus
            - comp.activity_penalty
            - comp.stress_penalty
        )
        # Scale from theoretical range [55, 155] down to [0, 100]
        # Practical range is roughly [60, 130] → map to [0, 100]
        comp.raw_score = max(0.0, min(100.0, (raw - 55) * (100 / 100)))
        # Alternative simpler clamp: just let it be the computed value clamped
        comp.raw_score = max(0.0, min(100.0, raw - 55))

        return comp

    @staticmethod
    def _apply_ema(today_raw: float, yesterday_smoothed: float | None) -> float:
        """Apply exponential moving average for day-to-day stability."""
        if yesterday_smoothed is None:
            return today_raw
        smoothed = EMA_TODAY_WEIGHT * today_raw + EMA_YESTERDAY_WEIGHT * yesterday_smoothed
        return max(0.0, min(100.0, round(smoothed, 1)))

    @staticmethod
    def _tier_lookup(value: float, tiers: list[tuple[float, float]]) -> float:
        """Look up a value in a tier table. Returns the penalty for the first matching tier."""
        for threshold, penalty in tiers:
            if value <= threshold:
                return penalty
        return tiers[-1][1]

    # ── Database Queries ───────────────────────────────────

    async def _get_metric(
        self, user_id: UUID, target: date
    ) -> DailyHealthMetric | None:
        """Fetch the daily metric for a specific date."""
        result = await self.db.execute(
            select(DailyHealthMetric).where(
                DailyHealthMetric.user_id == user_id,
                DailyHealthMetric.date == target,
            )
        )
        return result.scalar_one_or_none()

    async def _compute_baselines(
        self, user_id: UUID, target: date
    ) -> Baselines:
        """
        Compute rolling baselines from historical data.
        - 7-day RHR average (excluding today)
        - 7-day sleep average (excluding today)
        - 14-day steps average (excluding today)
        - 14-day calories average (excluding today)
        """
        baselines = Baselines()

        # 7-day window for RHR and sleep
        seven_start = target - timedelta(days=7)
        result_7d = await self.db.execute(
            select(
                func.avg(DailyHealthMetric.resting_hr),
                func.avg(DailyHealthMetric.sleep_minutes),
            ).where(
                DailyHealthMetric.user_id == user_id,
                DailyHealthMetric.date >= seven_start,
                DailyHealthMetric.date < target,
                DailyHealthMetric.data_quality != "missing",
            )
        )
        row_7d = result_7d.one_or_none()
        if row_7d:
            baselines.rhr_7d = round(row_7d[0], 1) if row_7d[0] else None
            baselines.sleep_7d = round(row_7d[1], 1) if row_7d[1] else None

        # 14-day window for steps and calories
        fourteen_start = target - timedelta(days=14)
        result_14d = await self.db.execute(
            select(
                func.avg(DailyHealthMetric.steps),
                func.avg(DailyHealthMetric.calories_burned),
            ).where(
                DailyHealthMetric.user_id == user_id,
                DailyHealthMetric.date >= fourteen_start,
                DailyHealthMetric.date < target,
                DailyHealthMetric.data_quality != "missing",
            )
        )
        row_14d = result_14d.one_or_none()
        if row_14d:
            baselines.steps_14d = round(row_14d[0], 1) if row_14d[0] else None
            baselines.calories_14d = round(row_14d[1], 1) if row_14d[1] else None

        return baselines

    async def _get_previous_score(
        self, user_id: UUID, target: date
    ) -> float | None:
        """Get yesterday's smoothed score for EMA calculation."""
        yesterday = target - timedelta(days=1)
        result = await self.db.execute(
            select(ReadinessScore.score).where(
                ReadinessScore.user_id == user_id,
                ReadinessScore.date == yesterday,
            )
        )
        row = result.scalar_one_or_none()
        return row if row else None

    async def _upsert_score(
        self,
        user_id: UUID,
        target: date,
        components: ScoreComponents,
        baselines: Baselines,
    ):
        """Insert or update the readiness score for a given date."""
        stmt = pg_insert(ReadinessScore).values(
            user_id=user_id,
            date=target,
            score=components.smoothed_score,
            raw_score=components.raw_score,
            sleep_recovery=components.sleep_recovery,
            baseline_bonus=components.baseline_bonus,
            activity_penalty=components.activity_penalty,
            stress_penalty=components.stress_penalty,
            baseline_rhr_7d=baselines.rhr_7d,
            baseline_sleep_7d=baselines.sleep_7d,
            baseline_steps_14d=baselines.steps_14d,
            baseline_cal_14d=baselines.calories_14d,
        )
        stmt = stmt.on_conflict_on_constraint("uq_readiness_user_date").do_update(
            set_={
                "score": stmt.excluded.score,
                "raw_score": stmt.excluded.raw_score,
                "sleep_recovery": stmt.excluded.sleep_recovery,
                "baseline_bonus": stmt.excluded.baseline_bonus,
                "activity_penalty": stmt.excluded.activity_penalty,
                "stress_penalty": stmt.excluded.stress_penalty,
                "baseline_rhr_7d": stmt.excluded.baseline_rhr_7d,
                "baseline_sleep_7d": stmt.excluded.baseline_sleep_7d,
                "baseline_steps_14d": stmt.excluded.baseline_steps_14d,
                "baseline_cal_14d": stmt.excluded.baseline_cal_14d,
            }
        )
        await self.db.execute(stmt)
        await self.db.commit()


# ═══════════════════════════════════════════════════════════
# HELPER: Score Labels & Colors
# ═══════════════════════════════════════════════════════════

def score_label(score: float) -> str:
    """Human-friendly label for a readiness score."""
    if score >= 80:
        return "Excellent"
    elif score >= 60:
        return "Good"
    elif score >= 40:
        return "Fair"
    else:
        return "Low"


def score_color(score: float) -> str:
    """Hex color for the readiness score ring."""
    if score >= 80:
        return "#22C55E"   # green
    elif score >= 60:
        return "#3B82F6"   # blue
    elif score >= 40:
        return "#F59E0B"   # amber
    else:
        return "#EF4444"   # red
