---
name: api-cost-guard
description: Monitors, audits, and enforces daily and monthly budget caps across Gemini API, Vertex AI, image generation, and GitHub Actions minutes with tiered throttling.
---

# API Cost & Quota Guard (`api-cost-guard`)

Use this skill to track real-time API spend, enforce monthly financial budgets, manage Google AI Studio free-tier quotas, and execute automated graceful degradation when consumption thresholds are reached across **IPO Bulletin (`ipobulletin.com`)**.

## Companion Files
- [cost_tracking_guide.md](cost_tracking_guide.md) — Operational reference for per-token cost calculations, spend log schemas (`text_spend.json`, `image_spend.json`), tiered throttling triggers, and quota triage.

---

## 1. Budget Architecture & Cost Ceilings

Monthly financial and compute limits are strictly enforced:

| Resource Domain | Monthly Target / Cap | Primary Engine | Tracking Mechanism |
|---|---|---|---|
| **Text Generation** | $< \$5.00 / \text{month}$ | `gemini-2.5-flash` / `1.5-flash` | `data/text_spend.json` |
| **Image Generation** | $\le \$15.00 / \text{month}$ | Gemini Imagen / Cloud Vision | `data/image_spend.json` |
| **GitHub Actions** | $< 1,800\text{ min} / \text{month}$ | Ubuntu-24.04 Runners | GitHub Actions Billing API |
| **Hosting & Domain** | Fixed monthly subscription | IONOS / LiteSpeed Server | Fixed Infrastructure |

---

## 2. Four-Tier Budget Enforcement Matrix

```
[Tier 1: Normal (<70%)] ──> [Tier 2: Advisory (70-90%)]
                                     │
[Tier 4: Hard Stop (100%)] <── [Tier 3: Critical (>90%)]
```

### Tier 1: Normal Operations ($< 70\%$ Budget Consumed)
- Full multimodal pipeline active: Generate 800–1,200 word analysis + bespoke featured scene illustration.
- Hourly publication pacing runs according to standard scheduled governor.

### Tier 2: Advisory Warning ($70\% - 90\%$ Budget Consumed)
- System logs budget advisory in `DAILY_<date>.md` daily notes.
- Restrict ancillary Cloud Vision scene inspection calls; reuse cached company profile imagery.

### Tier 3: Critical Conservation ($> 90\%$ Budget Consumed)
- **Model Downgrade**: Automatically switch text generation prompts to ultra-lean `gemini-1.5-flash-8b`.
- **Image Conservation**: Skip synthetic image generation; assign standard branded topical fallback cards (`assets/images/fallback_*.webp`).

### Tier 4: Hard Ceiling Emergency Stop ($100\%$ Budget Reached)
- Pipeline immediately refuses additional paid model calls.
- Automated alert dispatched to Raj with current spend ledger.

---

## 3. Google AI Studio Quota (Error 429) Protocol

When encountering `429 RESOURCE_EXHAUSTED` responses:
1. **Exponential Backoff**: Pipeline retries up to 3 times with progressive delays: $2\text{ s} \rightarrow 4\text{ s} \rightarrow 8\text{ s}$.
2. **Model Fallback Chain**:
   $$\text{gemini-2.5-flash} \longrightarrow \text{gemini-1.5-flash} \longrightarrow \text{gemini-1.5-flash-8b}$$
3. **Outcome Recording**: If all model tiers report exhaustion, record `run_outcome` as `quota_exhausted` in `data/publish_log.jsonl` without crashing the GitHub Actions runner.
