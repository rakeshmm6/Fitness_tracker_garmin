# Scaling & Future Integration Notes

## Current Architecture Scaling Path

### Database
- **Connection pooling**: SQLAlchemy async pool configured at 20 connections + 10 overflow
- **Indexing**: All query patterns covered by composite indexes on `(user_id, date DESC)`
- **Partitioning**: When `daily_health_metrics` exceeds ~50M rows, partition by month using PostgreSQL range partitioning on `date`
- **Read replicas**: Route all `GET` endpoints to read replicas; write operations (sync, compute) stay on primary

### Background Jobs
- **Current**: APScheduler in-process (fine for <10k users)
- **Scale to**: Celery + Redis broker for distributed task processing
- **Job design**: Each user's sync is an independent task → trivially parallelizable
- **Rate limiting**: Google Fit API has per-user quotas; implement exponential backoff

### Caching (Redis)
- Cache dashboard responses per user with 5-minute TTL
- Cache readiness history per user with 15-minute TTL
- Invalidate on sync completion
- Pattern: `vitalpulse:dashboard:{user_id}` → JSON payload

### API Layer
- **Horizontal scaling**: FastAPI is stateless; add instances behind a load balancer
- **Rate limiting**: Add middleware (e.g., `slowapi`) to prevent abuse: 60 req/min per user
- **CDN**: Not applicable (personalized data), but consider edge caching for static assets

## HRV Integration Plan

When HRV data becomes available (via Google Fit or direct wearable SDK):

### Data Source
```
Scope: https://www.googleapis.com/auth/fitness.heart_rate.read
Data type: com.google.heart_rate.summary (contains HRV if available)
```

### Schema Addition
```sql
ALTER TABLE daily_health_metrics ADD COLUMN hrv_rmssd REAL;  -- ms
ALTER TABLE daily_health_metrics ADD COLUMN hrv_sdnn REAL;   -- ms
```

### Algorithm Enhancement

**Replace RHR-based Stress Penalty with HRV-based:**

```python
# Current (RHR proxy):
stress_penalty = tier_lookup(rhr_delta, STRESS_TIERS)

# HRV-enhanced:
hrv_delta = baseline_hrv_7d - today_hrv  # lower HRV = more stress
stress_penalty = tier_lookup(hrv_delta, HRV_STRESS_TIERS)

HRV_STRESS_TIERS = [
    (0, 0),       # HRV at or above baseline → no penalty
    (5, 3),       # 1–5ms below → mild
    (10, 7),      # 6–10ms → moderate
    (20, 11),     # 11–20ms → elevated
    (inf, 15),    # >20ms below → high stress
]
```

**Add HRV Recovery Bonus to Sleep Recovery:**
```python
# If nightly HRV trend is increasing:
if today_hrv > yesterday_hrv:
    sleep_recovery += min(5, (today_hrv - yesterday_hrv) * 0.5)
```

### Migration Strategy
1. Start collecting HRV data alongside existing metrics (no algorithm change)
2. After 14 days of HRV data per user, compute parallel scores (RHR-based vs HRV-based)
3. Validate HRV-based scores produce less noise and better correlate with perceived readiness
4. Gradually blend: `stress = 0.3 * rhr_penalty + 0.7 * hrv_penalty`
5. After 30 days, switch fully to HRV-based if metrics improve

## Additional Future Enhancements

### Training Load (TSS/TRIMP style)
- Track acute (7-day) vs chronic (28-day) training load ratio
- Flag injury risk when acute:chronic > 1.5
- Requires activity type + intensity data

### Recovery Advisor
- "Based on your readiness, today is a good day for: [Easy run / Strength / Rest]"
- Simple rule engine on score tiers, not ML

### Social / Gamification
- Anonymous readiness averages by age group
- Weekly streaks for maintaining readiness > 70
- No competitive leaderboards (avoid negative psychological pressure)

### Notification System
- Morning readiness summary push notification
- "Your readiness dropped to Fair — consider lighter activity today"
- Configurable quiet hours and frequency

## Google Play Health Data Compliance

### Required Disclosures
- Prominent in-app privacy disclosure before requesting Fit permissions
- Data types collected and purpose clearly stated
- No data sharing with third parties

### Restricted Scopes
- All Google Fit scopes used are READ-ONLY
- No derived medical claims from the data
- Clear "not a medical device" disclaimer throughout UI

### Data Handling
- Token encryption at rest (use Fernet symmetric encryption for stored OAuth tokens)
- User data deletion endpoint: `DELETE /user/data` → cascading delete of all user data
- Data export endpoint: `GET /user/export` → JSON download of all stored data
- GDPR compliance: 30-day auto-delete after account deletion
