# Morning Brief Schedule & Configuration

`tools/morning_brief.py` controls the daily Morning Brief and Sunday Roundup emails.

## Environment Variables

All variables are optional, specified in **24-hour HH:MM format in IST**.

| Variable | Default | Description |
|---|---|---|
| `BRIEF_WINDOW_START_IST` | `07:25` | Daily Morning Brief send window start (IST) |
| `BRIEF_WINDOW_END_IST` | `08:30` | Daily Morning Brief send window end (IST) |
| `BRIEF_WEEKLY_WINDOW_START_IST` | `08:55` | Sunday Roundup send window start (IST) |
| `BRIEF_WEEKLY_WINDOW_END_IST` | `10:00` | Sunday Roundup send window end (IST) |
| `BRIEF_LATE_CUTOFF_IST` | *(empty = off)* | Late send cutoff time (IST). Allows sends after window end up to cutoff if unsent today. |
| `FORCE` | `false` | Set to `true` or `1` to bypass send window and idempotency checks. |

*Note: If invalid values are provided (bad HH:MM format, end time before start time, or cutoff before window end), the system logs a single warning line and falls back to default values without crashing.*

---

## Ready-to-use Workflow Environment Configurations

Paste one of these snippets directly into the `env:` block of `.github/workflows/morning-brief.yml`:

### (a) Strict Schedule (Default Behaviour: 07:25 to 08:30 IST)
```yaml
env:
  BRIEF_WINDOW_START_IST: "07:25"
  BRIEF_WINDOW_END_IST: "08:30"
```

### (b) Allow Late Catch-up Sends Until 14:30 IST
Allows sending if GitHub Actions cron triggers up to ~6 hours late, provided today's IST issue hasn't been sent yet.
```yaml
env:
  BRIEF_WINDOW_START_IST: "07:25"
  BRIEF_WINDOW_END_IST: "08:30"
  BRIEF_LATE_CUTOFF_IST: "14:30"
```

### (c) Manual Catch-up / Force Run
Bypasses window restrictions and idempotency checks for emergency manual dispatches via workflow dispatch inputs.
```yaml
env:
  FORCE: "true"
```
