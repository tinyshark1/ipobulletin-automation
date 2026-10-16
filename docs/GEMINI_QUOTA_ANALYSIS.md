# Gemini Free-Tier Quota Analysis & Safe Caps

**Status**: Verified & Active  
**Author**: Antigravity  
**Date**: October 2026  
**Applicability**: IPO Bulletin Publishing Engine (L1 GitHub Actions, L2 WordPress Fallback, L3 Cloud Run)

---

## 1. Executive Summary

IPO Bulletin utilizes Google Gemini models (`gemini-2.5-flash`, `gemini-flash-latest`, and `gemini-2.5-flash-image`) for automated primary market equity research, article synthesis, and scene image generation.

Based on actual October 2026 telemetry (`data/text_spend.json`):
- **Calls in October (1–16 Oct)**: 509 total calls (~31 calls/day).
- **Tokens in October**: 4,724,928 total tokens (2.95M prompt, 1.78M output).
- **Total Spend (October to date)**: **$0.924 USD** (~$0.058 / day).
- **Monthly Budget Cap**: **$15.00 USD** (`GEMINI_TEXT_MONTHLY_BUDGET_USD`). Current utilization is **6.16%** of budget.

---

## 2. Gemini Free-Tier Quotas vs. Production Workload

| Quota Metric | Gemini Free-Tier Limit | IPO Bulletin Production Usage | % of Limit Used | Headroom Margin |
|---|---|---|---|---|
| **Requests Per Minute (RPM)** | **15 RPM** | ~1 to 2 calls / min (sequential) | **6.7% – 13.3%** | 7.5x – 15x safe |
| **Tokens Per Minute (TPM)** | **1,000,000 TPM** | ~5,000 – 7,000 tokens / run | **0.5% – 0.7%** | 140x safe |
| **Requests Per Day (RPD)** | **1,500 RPD** | 30 – 50 calls / day (at 10 posts/day) | **2.0% – 3.3%** | 30x – 50x safe |
| **Daily Posts Target** | 10 posts / day max | 1 post / hourly window (07:00–22:00 IST) | 100% compliant | Controlled |

### Detailed Call Breakdown per Published Article
For every published article, the pipeline executes:
1. **Article Generation Call** (`gemini-2.5-flash`): ~3,000 prompt tokens, ~2,000 output tokens.
2. **Headline Differentiation Call** (only when wire similarity > 0.65): ~300 tokens (`gemini-flash-lite`).
3. **Product Hint Call** (only if company profile is not yet cached in `data/company_profiles.json`): ~150 tokens.
4. **Editorial Scene Image Vision Score** (`gemini-2.5-flash` vision): ~800 tokens.

Total per article: **2 to 4 requests**, consuming **~6,000 tokens**.  
At 10 articles/day, total requests = **30 to 40 requests/day**, well below the 1,500 daily limit.

---

## 3. What Fails at the Limit (Failure Modes & Impact Analysis)

When limits or quotas are reached, the system responds deterministically:

### A. Burst Limit (15 RPM Exceeded)
- **Symptom**: HTTP 429 `RESOURCE_EXHAUSTED` / `Too Many Requests`.
- **Root Cause**: Rapid consecutive calls (e.g., test suite running unmocked calls, or batch processing loops).
- **System Behavior**:
  - `content/retry.py` intercepts HTTP 429 with exponential backoff and randomized jitter (`1s, 2s, 4s...`).
  - `backup_first` rotates to the next model in the priority chain (`gemini-flash-latest` -> `gemini-3-flash-preview`).
  - If all retries fail, `content/run_outcome.py` records `api_error: gemini-2.5-flash HTTP 429`.

### B. Daily Free-Tier Limit (1,500 RPD Exceeded)
- **Symptom**: Persistent HTTP 429 quota exhaustion until UTC midnight (05:30 IST).
- **System Behavior**:
  - Model calls fail across the remainder of the day.
  - If `ALLOW_CLAUDE_FALLBACK=on`, the pipeline falls back to Claude Haiku (`content/article_generator.py`).
  - If Claude is off, `generate_article()` returns `None`. The hourly publishing slot is skipped cleanly without creating corrupted/empty posts or crashing CI.

### C. Monthly Budget Cap Exceeded (`$15.00` reached)
- **Symptom**: `is_text_budget_available()` evaluates to `False`.
- **System Behavior**:
  - Direct calls to Gemini text models are intercepted before network execution:
    `[TEXT GUARD] Monthly Gemini text budget reached ($15.00 / $15.00); skipping Gemini text`.
  - Zero bill shock guarantee.

### D. Image Generation API Error / Budget Exhaustion
- **Symptom**: `gemini-2.5-flash-image` quota exhausted or monthly image spend cap reached (`data/image_spend.json`).
- **System Behavior**:
  - `media/scene_image_engine.py` automatically falls back to an SVG / branded editorial graphic card.
  - Article publication is **never blocked** by image API failures.

---

## 4. Current Protections & Hard Guards

1. **Hourly Pacing Governor** (`content/publish_pace.py`):
   - Limits publishing to 1 post per hour between 07:00 and 22:00 IST.
   - Prevents burst requests.
2. **Text Spend Guard** (`content/text_spend_guard.py`):
   - Real-time accounting of token usage and USD cost.
   - Enforces the $15.00 monthly cap.
3. **Multi-Model Fallback Chain**:
   - `gemini-2.5-flash` -> `gemini-flash-latest` -> `gemini-3-flash-preview` -> Claude (optional) -> Skip cleanly.
4. **Offline Caching**:
   - Company product profiles are cached in `data/company_profiles.json`.
   - Prevents duplicate entity research queries.

---

## 5. Safe Caps Implementation Recommendations

To ensure 100% uptime and zero quota collisions:
1. **Inter-Call Sleep (Safe Spacing)**: Maintain a minimum 3.0-second delay between sequential LLM calls in a single pipeline run to guarantee RPM never exceeds 10 RPM.
2. **Daily Request Alert**: Add a soft warning if daily requests exceed 500 calls (33% of the free-tier cap).
3. **Hard Daily Cap**: Set a hard daily circuit breaker at 1,000 requests/day to preserve a 500-request safety buffer for emergency/manual runs.
4. **Maintain Free-Tier Status**: Given current usage is ~$0.92/month for 500+ calls, the Google AI Studio free tier / low-cost tier provides indefinite runway without infrastructure costs.
