# Example API Payloads

## 1. POST /auth/google

### Request
```json
{
  "code": "4/0AY0e-g7..."
}
```

### Response (200)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "display_name": "Rakesh Kumar",
  "email": "rakesh@example.com"
}
```

---

## 2. POST /sync/google-fit

### Request
```json
{
  "lookback_days": 14
}
```

### Response (200)
```json
{
  "status": "success",
  "days_synced": 14,
  "message": "Synced 14 days and recomputed scores."
}
```

---

## 3. GET /readiness/today

### Response (200)
```json
{
  "date": "2026-02-16",
  "score": 74.2,
  "raw_score": 76.0,
  "components": {
    "sleep_recovery": 31.5,
    "baseline_bonus": 5.0,
    "activity_penalty": 10.0,
    "stress_penalty": 3.0
  },
  "label": "Good",
  "color": "#3B82F6"
}
```

---

## 4. GET /readiness/history?days=7

### Response (200)
```json
{
  "days": [
    {
      "date": "2026-02-16",
      "score": 74.2,
      "raw_score": 76.0,
      "components": {
        "sleep_recovery": 31.5,
        "baseline_bonus": 5.0,
        "activity_penalty": 10.0,
        "stress_penalty": 3.0
      },
      "label": "Good",
      "color": "#3B82F6"
    },
    {
      "date": "2026-02-15",
      "score": 82.1,
      "raw_score": 84.0,
      "components": {
        "sleep_recovery": 40.0,
        "baseline_bonus": 10.0,
        "activity_penalty": 0.0,
        "stress_penalty": 0.0
      },
      "label": "Excellent",
      "color": "#22C55E"
    },
    {
      "date": "2026-02-14",
      "score": 55.8,
      "raw_score": 52.0,
      "components": {
        "sleep_recovery": 22.0,
        "baseline_bonus": 0.0,
        "activity_penalty": 20.0,
        "stress_penalty": 7.0
      },
      "label": "Fair",
      "color": "#F59E0B"
    }
  ],
  "average_7d": 70.7
}
```

---

## 5. GET /battery/today

### Response (200)
```json
{
  "date": "2026-02-16",
  "battery_start": 42.0,
  "battery_end": 65.3,
  "recharge_amount": 38.7,
  "drain_amount": 15.4,
  "label": "Good"
}
```

---

## 6. GET /dashboard (combined)

### Response (200)
```json
{
  "readiness": {
    "date": "2026-02-16",
    "score": 74.2,
    "raw_score": 76.0,
    "components": {
      "sleep_recovery": 31.5,
      "baseline_bonus": 5.0,
      "activity_penalty": 10.0,
      "stress_penalty": 3.0
    },
    "label": "Good",
    "color": "#3B82F6"
  },
  "battery": {
    "date": "2026-02-16",
    "battery_start": 42.0,
    "battery_end": 65.3,
    "recharge_amount": 38.7,
    "drain_amount": 15.4,
    "label": "Good"
  },
  "metrics": {
    "date": "2026-02-16",
    "steps": 8432,
    "calories_burned": 2150.5,
    "active_minutes": 45,
    "resting_hr": 62.3,
    "average_hr": 74.8,
    "sleep_minutes": 430.0,
    "deep_sleep_pct": 0.18,
    "rem_sleep_pct": 0.22,
    "light_sleep_pct": 0.60,
    "data_quality": "full"
  },
  "history": [
    {
      "date": "2026-02-16",
      "score": 74.2,
      "raw_score": 76.0,
      "components": {
        "sleep_recovery": 31.5,
        "baseline_bonus": 5.0,
        "activity_penalty": 10.0,
        "stress_penalty": 3.0
      },
      "label": "Good",
      "color": "#3B82F6"
    }
  ]
}
```
