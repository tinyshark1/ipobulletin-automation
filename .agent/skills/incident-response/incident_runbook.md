# Production Incident Runbook & Triage Playbook

Operational runbook for handling live production incidents on **IPO Bulletin (`ipobulletin.com`)**.

---

## 1. Quick Emergency Triage Commands

### Draft an Offending Post Immediately
```bash
# Set post to draft via local CLI (retains post record safely without deleting)
python tools/retire_posts.py --ids <POST_ID> --draft-only --execute
```

### Check Live WordPress Health & Response Code
```bash
# Verify homepage HTTP status and response time
curl -I -s https://ipobulletin.com/
```

### Inspect Recent Actions Workflow Runs
```bash
# Check status of recent publishing jobs
python tools/check_publish_runs.py
```

### Verify Bot State & Git Divergence
```bash
# Verify bot-state branch synchronization
git fetch origin bot-state
git log -n 5 origin/bot-state --oneline
```

---

## 2. Recovery Playbooks

### Playbook 1: Site Down / 500 Fatal Error (Post-Deploy)
1. **Identify Offending Commit**: Check `git log -n 5 --oneline` on `main`.
2. **Revert Commit**:
   ```bash
   git revert <COMMIT_HASH> -m 1
   git push origin main
   ```
3. **Emergency Plugin Rollback**: If caused by a newly uploaded zip, log into IONOS / hosting file manager, navigate to `wp-content/plugins/`, and rename the directory to `.disabled`.

### Playbook 2: Publisher Stalled (> 2 Hours Inactive)
1. Check GitHub Actions status: verify if workflow queue is paused or delayed by GitHub service degradation.
2. Verify Gemini API quota: run `python tools/inspect_gemini_usage.py` to confirm whether free-tier RPM/RPD limits were reached.
3. Test manual workflow trigger:
   ```bash
   python tools/trigger_publish.py
   ```

---

## 3. Standard Post-Mortem Template

Record in `h-a-exchange/antigravity-notes/INCIDENT_<YYYY-MM-DD>_<slug>.md`:

```markdown
# Incident Post-Mortem: [Short Incident Title]

- **Date & Time**: YYYY-MM-DD, HH:MM to HH:MM IST (Duration: XX minutes)
- **Severity**: Sev 1 / Sev 2 / Sev 3 / Sev 4 / Sev 5
- **Impacted Services**: [Homepage / Specific URLs / Hourly Pipeline / Plugin]
- **Incident Commander / Responder**: Antigravity / Claude / Raj

### 1. Summary
A brief description of what broke, how it was detected, and what customer-facing impact occurred.

### 2. Timeline (IST)
- **HH:MM**: Incident occurred / bad commit merged.
- **HH:MM**: Incident detected via automated watchdog / manual inspection.
- **HH:MM**: Containment action executed (post drafted / commit reverted).
- **HH:MM**: Root cause identified and full recovery verified.

### 3. Root Cause Analysis (5 Whys)
1. Why did the failure occur? ...
2. Why was it not caught before deploy? ...
3. Why was the test suite insufficient? ...

### 4. Preventive Actions
- [ ] Add regression test in `tests/test_...py`.
- [ ] Update gate validation in `quality/prepublish_gate.py`.
- [ ] Document lesson in knowledge base.
```
