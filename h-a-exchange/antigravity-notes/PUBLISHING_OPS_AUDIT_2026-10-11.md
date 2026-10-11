# S5 `publishing-ops-monitor` Live Operations Audit (2026-10-11 IST)

**Skill Applied:** `publishing-ops-monitor` (`.agent/skills/publishing-ops-monitor/SKILL.md` / `skills/publishing-ops-monitor/SKILL.md`)

---

## 1. L1 / L2 / L3 Live Health Snapshot (`08:19 IST`, 11 Oct 2026)

| Layer | Component | Live Check Result | Status |
| :---: | :--- | :--- | :---: |
| **L1** | GitHub Actions (`content.run_outcome show`) | `2026-10-11 07:19 IST run #1236 (schedule): published - #5201` (overnight runs `#1227–#1235` cleanly recorded `outside_window`) | **HEALTHY** |
| **L2** | WordPress Observer (`GET /wp-json/ipob-publisher/v1/outcome`) | `HTTP 200 OK` (`ipob-publisher 1.4.0` live; slot `2026-10-11T07` recorded `L1 published #5201, [tokens=11781]`) | **HEALTHY** |
| **L3** | Cloud Run Job (`python -m cloud.run_job --check-only`) | `[L3] nothing to do: IST 08:19: too early in the slot (L1 / L2 still have time)` | **READY** |

---

## 2. Gemini Text & Image Spend Quotas (`11 Oct 2026`)
- **Text Spend (`data/text_spend.json`)**: `$0.6913 / $15.00` (`4.6%` used, `$14.31` remaining; `380` calls, `3.28M` tokens).
- **Image + Vision Spend (`data/scene_history.json`)**: `$8.27 / $20.00` (`41.3%` used, `$11.73` remaining; `143` image calls, `30` vision calls, `19` profile calls).
- **Missed-Slot / Stall Issues**: `0` open `Publisher stalled` issues; `empty_streak = 0`.
