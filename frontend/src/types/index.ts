/**
 * VitalPulse Type Definitions
 * ===========================
 * Mirrors backend Pydantic schemas for type-safe API integration.
 */

// ── Auth ──────────────────────────────────────────────────

export interface GoogleAuthRequest {
  code: string;
  redirect_uri?: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  display_name: string | null;
  email: string;
}

// ── Health Metrics ────────────────────────────────────────

export interface HealthMetric {
  date: string;
  steps: number | null;
  calories_burned: number | null;
  active_minutes: number | null;
  resting_hr: number | null;
  average_hr: number | null;
  sleep_minutes: number | null;
  deep_sleep_pct: number | null;
  rem_sleep_pct: number | null;
  light_sleep_pct: number | null;
  data_quality: 'full' | 'partial' | 'missing';
}

// ── Readiness ─────────────────────────────────────────────

export interface ReadinessComponents {
  sleep_recovery: number;
  baseline_bonus: number;
  activity_penalty: number;
  stress_penalty: number;
}

export interface ReadinessScore {
  date: string;
  score: number;
  raw_score: number;
  components: ReadinessComponents;
  label: 'Excellent' | 'Good' | 'Fair' | 'Low';
  color: string;
}

export interface ReadinessHistory {
  days: ReadinessScore[];
  average_7d: number | null;
}

// ── Body Battery ──────────────────────────────────────────

export interface BatteryState {
  date: string;
  battery_start: number;
  battery_end: number;
  recharge_amount: number;
  drain_amount: number;
  label: 'Fully Charged' | 'Good' | 'Low' | 'Depleted';
}

// ── Dashboard ─────────────────────────────────────────────

export interface DashboardData {
  readiness: ReadinessScore | null;
  battery: BatteryState | null;
  metrics: HealthMetric | null;
  history: ReadinessScore[];
}

// ── Sync ──────────────────────────────────────────────────

export interface SyncResponse {
  status: string;
  days_synced: number;
  message: string;
}

// ── Navigation ────────────────────────────────────────────

export type RootStackParamList = {
  Login: undefined;
  Main: undefined;
};

export type MainTabParamList = {
  Dashboard: undefined;
  History: undefined;
  Settings: undefined;
};
