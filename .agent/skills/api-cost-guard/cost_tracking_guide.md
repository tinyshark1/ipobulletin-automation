# API Spend Tracking & Quota Triage Guide

Operational guide for tracking and controlling API expenditures on **IPO Bulletin (`ipobulletin.com`)**.

---

## 1. Spend Ledger Schemas

### `data/text_spend.json`
```json
{
  "month": "2026-10",
  "budget_usd": 5.00,
  "spent_usd": 1.42,
  "calls": 284,
  "models": {
    "gemini-2.5-flash": {"calls": 210, "spent_usd": 1.15},
    "gemini-1.5-flash": {"calls": 74, "spent_usd": 0.27}
  },
  "last_updated": "2026-10-16T16:30:00Z"
}
```

### `data/image_spend.json`
```json
{
  "month": "2026-10",
  "budget_usd": 15.00,
  "spent_usd": 11.29,
  "generated_images": 142,
  "vision_audits": 86,
  "last_updated": "2026-10-16T16:30:00Z"
}
```

---

## 2. Spend Tracking & Cost Formulas

1. **Gemini 2.5 Flash Input & Output Rates**:
   - Prompt Tokens: $\approx \$0.075 / 1\text{M tokens}$
   - Completion Tokens: $\approx \$0.30 / 1\text{M tokens}$
   - An average 1,000-word article consumes $\approx 2,500$ prompt tokens and $\approx 1,200$ completion tokens ($\approx \$0.00055$ per post).
2. **Vision Inspection Rates**:
   - Google Cloud Vision API: $\$1.50 / 1,000$ images ($\approx \$0.0015$ per call).
3. **Monthly Reset Protocol**:
   - On the 1st of every calendar month at 00:00 UTC, the pipeline archives the previous month's ledger to `data/archive_spend_<YYYY-MM>.json` and initializes new counters.

---

## 3. Quota Exhaustion Triage Protocol

If GitHub Actions reports `429 RESOURCE_EXHAUSTED`:
1. Check current requests per minute (RPM) and requests per day (RPD) in Google AI Studio dashboard.
2. Confirm that hourly publish runs do not execute concurrent sub-calls without pacing delays.
3. If free tier limits are permanently exceeded by volume growth, inform Raj with exact token telemetry to evaluate adding a small paid billing account cap ($\le \$5.00/\text{month}$).
