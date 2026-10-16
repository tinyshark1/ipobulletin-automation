---
name: incident-response
description: Rapid containment, triage, rollback procedures, and post-mortem protocols for site outages, erroneous posts, broken plugins, publishing stalls, and credential leaks.
---

# Incident Response (`incident-response`)

Use this skill during operational emergencies, production downtime, erroneous content releases, broken WordPress plugins, publishing pipeline failures, or security alerts on **IPO Bulletin (`ipobulletin.com`)**.

## Companion Files
- [incident_runbook.md](incident_runbook.md) — Step-by-step 10-minute containment workflows, emergency triage commands, rollback procedures, and post-mortem template.

---

## 1. Five Severity Classes

Every production event on IPO Bulletin is classified into one of five operational response tiers:

```
[Sev 1: Outage / WSOD] ──> [Sev 2: Bad Post Live] ──> [Sev 3: Plugin / Theme Break]
                                                               │
[Sev 5: Publishing Stall] <── [Sev 4: Credential Leak] <───────┘
```

1. **Sev 1: Site Outage / Downtime (White Screen of Death / HTTP 500 / 502)**
   - Symptoms: Homepage or articles fail to render; Cloudflare gateway errors; fatal PHP memory or syntax crashes.
   - Target Containment: Under **10 minutes**.
2. **Sev 2: Erroneous, Hallucinated, or Infringing Content Live**
   - Symptoms: An article with fabricated financial numbers, unauthorized stock recommendations ("Buy/Sell"), copyright-infringing images, or wrong ticker names is live.
   - Target Containment: Under **5 minutes**.
3. **Sev 3: Plugin or Theme Malfunction**
   - Symptoms: Layout broken, tables unformatted, REST endpoints failing with 500, or fatal errors following a plugin/theme update.
   - Target Containment: Under **15 minutes**.
4. **Sev 4: Secret or Credential Leak**
   - Symptoms: API key, application password, or token committed to public git, printed in public Action logs, or exposed in client JSON.
   - Target Containment: Under **15 minutes**.
5. **Sev 5: Publishing Pipeline Stalled**
   - Symptoms: Two consecutive scheduled hourly publishing slots fail or fail to trigger; zero posts published in $\ge 3$ hours during the 07:00–22:00 IST active window.
   - Target Containment: Under **30 minutes**.

---

## 2. Immediate 10-Minute Containment Protocols

### Scenario A: Erroneous Post Live (Sev 2)
Do not attempt an immediate rewrite while flawed content is live. Execute containment first:
1. **Change Status to Draft Immediately**:
   ```bash
   python tools/retire_posts.py --ids <POST_ID> --draft-only --execute
   ```
   Or via authenticated WordPress REST call:
   `POST /wp-json/wp/v2/posts/<POST_ID>` with `{"status": "draft"}`.
2. **Purge Cache**: Trigger LiteSpeed / Cloudflare cache purge for the URL.
3. **Inspect Logs**: Check `data/publish_log.jsonl` to trace which generation gate or prompt allowed the error.

### Scenario B: Fatal Plugin or Theme Breakage (Sev 1 / Sev 3)
1. **Safe-Mode Recovery**:
   - Rename offending plugin folder via SFTP/SSH: `wp-content/plugins/<plugin-slug>.broken`.
   - WordPress automatically deactivates missing plugins without crashing the entire runtime.
2. **Restore Previous Stable Release**:
   - Reinstall the last verified zip (e.g. `ipob-hubs-1.3.7.zip` or `ipob-publisher-1.4.1.zip`).

### Scenario C: Compromised Secret or Leaked Token (Sev 4)
1. **Instant Revocation**:
   - Invalidate the compromised token immediately at the provider (Google AI Studio, GitHub Personal Access Tokens, WordPress Application Passwords).
2. **Replace Secret**:
   - Update repository secrets (`GH_TOKEN`, `GEMINI_API_KEY`, `IPOB_API_KEY`).
3. **Git History Scrub**:
   - If committed to git, coordinate with Raj to purge the commit via `git filter-repo` or squash/revert, ensuring no secrets remain in remote branches.

---

## 3. Post-Mortem & Incident Documentation

Every resolved Sev 1–4 incident requires a post-mortem document recorded in `h-a-exchange/antigravity-notes/INCIDENT_<YYYY-MM-DD>_<slug>.md` covering:
- **Incident Summary**: Exact duration, affected URLs, and root cause.
- **Timeline (IST)**: Detection $\rightarrow$ Containment $\rightarrow$ Resolution $\rightarrow$ Verification.
- **Root Cause Analysis (5 Whys)**: Underlying system flaw (missing unit test, gate exception suppression, or unvalidated schema).
- **Preventive Action Items**: Mandatory test additions or gate constraints committed to prevent recurrence.
