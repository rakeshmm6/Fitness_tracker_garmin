"""
Pydantic schemas for API request/response serialization.
Strict typing, clear documentation, consumer-friendly field names.
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field


# ── Auth ──────────────────────────────────────────────────

class GoogleAuthRequest(BaseModel):
    """Client sends the Google OAuth authorization code."""
    code: str = Field(..., description="Google OAuth authorization code from client")
    redirect_uri: str | None = Field(None, description="Redirect URI used in the flow")


class AuthResponse(BaseModel):
    """Returned after successful authentication."""
    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    display_name: str | None = None
    email: str


# ── Health Metrics ────────────────────────────────────────

class HealthMetricOut(BaseModel):
    """Daily health data as displayed to the user."""
    date: date
    steps: int | None = None
    calories_burned: float | None = None
    active_minutes: int | None = None
    resting_hr: float | None = None
    average_hr: float | None = None
    sleep_minutes: float | None = None
    deep_sleep_pct: float | None = None
    rem_sleep_pct: float | None = None
    light_sleep_pct: float | None = None
    data_quality: str = "full"

    model_config = {"from_attributes": True}


# ── Readiness Score ───────────────────────────────────────

class ReadinessComponentsOut(BaseModel):
    """Breakdown of the readiness score components."""
    sleep_recovery: float = Field(..., ge=0, le=45)
    baseline_bonus: float = Field(..., ge=0, le=10)
    activity_penalty: float = Field(..., ge=0, le=30)
    stress_penalty: float = Field(..., ge=0, le=15)


class ReadinessOut(BaseModel):
    """Full readiness response for a single day."""
    date: date
    score: float = Field(..., ge=0, le=100, description="EMA-smoothed readiness score")
    raw_score: float = Field(..., ge=0, le=100, description="Raw score before smoothing")
    components: ReadinessComponentsOut
    label: str = Field(..., description="Human-friendly label: Excellent / Good / Fair / Low")
    color: str = Field(..., description="Hex color for the score ring")

    model_config = {"from_attributes": True}


class ReadinessHistoryOut(BaseModel):
    """Multi-day readiness history."""
    days: list[ReadinessOut]
    average_7d: float | None = None


# ── Body Battery ──────────────────────────────────────────

class BatteryOut(BaseModel):
    """Body battery state for a single day."""
    date: date
    battery_start: float = Field(..., ge=0, le=100)
    battery_end: float = Field(..., ge=0, le=100)
    recharge_amount: float
    drain_amount: float
    label: str

    model_config = {"from_attributes": True}


# ── Sync ──────────────────────────────────────────────────

class SyncRequest(BaseModel):
    """Optional parameters for manual sync."""
    lookback_days: int = Field(14, ge=1, le=90)


class SyncResponse(BaseModel):
    """Result of a sync operation."""
    status: str
    days_synced: int
    message: str


# ── Dashboard (combined response) ────────────────────────

class DashboardOut(BaseModel):
    """All-in-one response for the main dashboard screen."""
    readiness: ReadinessOut | None = None
    battery: BatteryOut | None = None
    metrics: HealthMetricOut | None = None
    history: list[ReadinessOut] = []
