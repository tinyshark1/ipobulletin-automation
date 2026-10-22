# RUNBOOK: Ticker Feed Deployment & Operations Plan

**Owner:** Raj K Verma  
**Engine:** `cloud/markets_feed.py`  
**Endpoint Target:** `https://api.ipobulletin.com/markets`  
**Status:** PROPOSAL ONLY — Awaiting Raj's Written Approval Before Live Provisioning  

---

## 1. Architecture Overview

```
 [Yahoo Finance Upstream]
            │
            │ (Rate-Limited: >= 2.0s sequential sleep, max 7 requests)
            ▼
┌───────────────────────────────┐
│     cloud/markets_feed.py     │  <-- Scheduled Runner (GitHub Actions or Cloud Run)
└───────────────────────────────┘
            │
            ▼ (Atomic JSON upload)
┌───────────────────────────────┐
│     api.ipobulletin.com       │  <-- Public REST CDN Endpoint
│   (/markets & /health)        │      Cache-Control: public, max-age=60
└───────────────────────────────┘
            │
            ▼ (wp_remote_get with 5m transient + 7-day stale cache)
┌───────────────────────────────┐
│     IPO Bulletin Theme 4.0.2  │  <-- Visitor Browsers
│      (Zero Yahoo calls)       │      Honest attribution: "Yahoo Finance via IPO Bulletin API"
└───────────────────────────────┘
```

---

## 2. Where It Runs (Two Deployment Options)

### Option A: GitHub Actions Cron Workflow (Recommended)
- **Why:** Zero additional server maintenance; runs entirely within existing GitHub repository budget.
- **Workflow File:** `.github/workflows/markets_feed.yml`
- **Schedule:**
  - `*/5 3-10 * * 1-5` (Every 5 minutes, Mon–Fri, 08:30–15:30 IST / 03:00–10:00 UTC).
  - `0 * * * *` (Hourly off-market and weekends for global commodities & forex).
- **Action:** Runs `python cloud/markets_feed.py --fetch`, verifies health with `--check-health`, and uploads to GCS bucket `gs://api.ipobulletin.com/markets.json`.

### Option B: Cloud Run Scheduled Job (GCP Serverless)
- **Why:** Ultra-low latency, co-located with `api.ipobulletin.com` infrastructure.
- **Trigger:** Cloud Scheduler calling Cloud Run Job every 5 minutes.
- **Cost:** ~$0.15/month under GCP free tier.

---

## 3. How `api.ipobulletin.com/markets` Gets the JSON

1. **Atomic Ingestion:**
   `cloud/markets_feed.py` generates `markets.json` locally, validates schema and symbol counts, then writes to the serving directory.
2. **CDN Caching Header:**
   ```http
   Content-Type: application/json; charset=utf-8
   Cache-Control: public, max-age=60, stale-while-revalidate=300
   Access-Control-Allow-Origin: *
   ```
3. **Health Check Endpoint:**
   `https://api.ipobulletin.com/health` returns HTTP 200 with JSON payload:
   ```json
   {
     "status": "healthy",
     "healthy": true,
     "age_minutes": 4.2,
     "available_symbols": 7,
     "missing_symbols": 0
   }
   ```
   If data is older than 30 minutes, it flags `"status": "stale"`.

---

## 4. Safe Failure Modes & Theme Handling

| Failure Scenario | Upstream Symptom | Theme 4.0.2 Response |
|---|---|---|
| **Yahoo Rate Limit / 429** | Single symbol fails | Feeds return `" — "` for that symbol with current IST timestamp. Other symbols render normally. |
| **API Outage / 502** | `api.ipobulletin.com` down | Theme falls back to 7-day stale transient, displays amber dot with `Delayed (age)` badge. |
| **Empty Endpoint / 404** | No JSON available | Theme renders clean `" — "` across all tickers. **Zero direct Yahoo calls are made from visitor page loads.** |

---

## 5. Step-by-Step Deployment Checklist for Raj

When hosting returns and Raj approves live deployment:

1. [ ] **Step 1:** Review the workflow definition in `.github/workflows/markets_feed.yml`.
2. [ ] **Step 2:** Ensure Google Cloud credentials for `api.ipobulletin.com` are stored in repository secrets (`GCP_SA_KEY`). (Raj enters keys directly).
3. [ ] **Step 3:** Trigger manual workflow dispatch to verify live push to `api.ipobulletin.com/markets`.
4. [ ] **Step 4:** Query `curl -I https://api.ipobulletin.com/markets` to verify HTTP 200 and JSON headers.
5. [ ] **Step 5:** Query `curl https://api.ipobulletin.com/health` to confirm `status: "healthy"`.
6. [ ] **Step 6:** Activate Theme 4.0.2 in WordPress admin and verify homepage ticker renders live values with honest attribution.
