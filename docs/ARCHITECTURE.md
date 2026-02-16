# VitalPulse — Fitness Readiness & Body Battery App

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        MOBILE CLIENT                                │
│  React Native (Android) + TypeScript                                │
│                                                                     │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────────────┐  │
│  │ Google   │  │Dashboard │  │ History   │  │ Settings         │  │
│  │ Sign-In  │  │  Screen  │  │  Screen   │  │ Screen           │  │
│  └────┬─────┘  └────┬─────┘  └─────┬─────┘  └──────────────────┘  │
│       │              │              │                                │
│  ┌────▼──────────────▼──────────────▼───────────────────────────┐  │
│  │               API Service Layer (Axios)                       │  │
│  └───────────────────────┬──────────────────────────────────────┘  │
└──────────────────────────┼──────────────────────────────────────────┘
                           │ HTTPS / JWT
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                        BACKEND (FastAPI)                             │
│                                                                      │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                     API Layer (Routers)                        │  │
│  │  POST /auth/google    POST /sync/google-fit                   │  │
│  │  GET  /readiness/today  GET /readiness/history                │  │
│  │  GET  /battery/today                                          │  │
│  └──────────┬────────────────────────────┬───────────────────────┘  │
│             │                            │                           │
│  ┌──────────▼──────────┐  ┌──────────────▼───────────────────┐     │
│  │   Auth Service      │  │   Google Fit Sync Service        │     │
│  │   (OAuth 2.0 + JWT) │  │   (REST API client)             │     │
│  └─────────────────────┘  └──────────────┬───────────────────┘     │
│                                          │                           │
│  ┌───────────────────────────────────────▼───────────────────────┐  │
│  │              Computation Engine                                │  │
│  │  ┌──────────────┐ ┌───────────────┐ ┌──────────────────────┐ │  │
│  │  │ Baseline     │ │ Readiness     │ │ Body Battery         │ │  │
│  │  │ Calculator   │ │ Score Engine  │ │ Simulator            │ │  │
│  │  └──────────────┘ └───────────────┘ └──────────────────────┘ │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                           │                                          │
│  ┌────────────────────────▼──────────────────────────────────────┐  │
│  │              Background Worker (APScheduler)                   │  │
│  │   • Daily sync (every 24h)                                    │  │
│  │   • Baseline recomputation                                    │  │
│  │   • Score recomputation                                       │  │
│  └───────────────────────────────────────────────────────────────┘  │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
       ┌────────────┐ ┌────────┐ ┌──────────────┐
       │ PostgreSQL │ │ Redis  │ │ Google Fit   │
       │            │ │ Cache  │ │ REST API     │
       │ • users    │ │(opt.)  │ │              │
       │ • metrics  │ └────────┘ └──────────────┘
       │ • scores   │
       │ • battery  │
       └────────────┘
```

## Data Flow

1. **User opens app** → App calls `POST /sync/google-fit`
2. **Backend** fetches last 14 days from Google Fit REST API
3. **Raw metrics** stored in `daily_health_metrics`
4. **Baselines** computed from rolling windows (7d RHR, 7d sleep, 14d steps/calories)
5. **Readiness score** calculated using weighted formula + EMA smoothing
6. **Body Battery** simulated using sleep recharge / activity drain model
7. **Results** returned to frontend for display

## Key Design Decisions

- **No HRV dependency**: Algorithm tuned for accuracy using RHR delta as stress proxy
- **EMA smoothing**: Prevents day-to-day score volatility (α=0.65 today, 0.35 yesterday)
- **Additive-then-subtractive model**: Starts at base, adds recovery, subtracts load
- **Consumer language only**: "Readiness", "Energy Level", no medical terminology
- **Google Fit REST API**: Server-side fetching via OAuth tokens (not on-device SDK)
