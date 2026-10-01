"""
Weekly email metrics (.github/workflows/email-metrics.yml, Mondays 09:17 IST): counts only, never addresses.

Reads ipob-mail 1.7.0 counters (GET /ipob/v1/mail-stats, /mail-referrals) for the last 7 full days (IST) and writes a
Markdown section: sends, unique opens (approximate), unique clicks, unsubscribes, bounces, complaints (not
reported by IONOS), win-back keeps, referrals; rates against the targets (open > 35 %, click > 4 %,
unsubscribe < 0.3 % per send). Appended to docs/EMAIL_METRICS.md and the workflow summary.

    python3 tools/email_metrics.py --out-md docs/EMAIL_METRICS.md [--summary "$GITHUB_STEP_SUMMARY"]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mailer import settings  # noqa: E402

IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
KINDS = (("brief", "Morning Brief"), ("weekly", "Sunday roundup"), ("ipo-alert", "IPO alerts"),
         ("welcome", "Welcome series"), ("winback", "Win-back"))
TARGETS = {"open": 0.35, "click": 0.04, "unsub": 0.003}
HEADER = "# Email metrics\n\nWeekly, counts only (no addresses). Written by `tools/email_metrics.py`.\n"


def _get(path: str):
    req = urllib.request.Request(f"{settings.SITE_URL}/wp-json/{path}",
                                 headers={"Accept": "application/json", **settings.wp_auth_header()})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def week(today: _dt.date) -> list:
    """The 7 full days before today, oldest first."""
    return [(today - _dt.timedelta(days=d)).isoformat() for d in range(7, 0, -1)]


def totals(days: dict, dates: list) -> dict:
    out = {}
    for d in dates:
        for what, per in (days.get(d) or {}).items():
            if isinstance(per, dict):
                for k, n in per.items():
                    out.setdefault(what, {}).setdefault(k, 0)
                    out[what][k] += int(n or 0)
    return out


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.1f} %" if d else "n/a"


def mark(rate: float, target: float, lower_is_better: bool = False) -> str:
    ok = rate < target if lower_is_better else rate > target
    return "on target" if ok else "off target"


def report(stats: dict, referrals: dict, today: _dt.date) -> str:
    dates = week(today)
    t = totals(stats.get("days") or {}, dates)
    g = lambda what, k: t.get(what, {}).get(k, 0)   # noqa: E731
    sends_total = sum(t.get("sends", {}).values())
    uo_total = sum(t.get("u_opens", {}).values())
    uc_total = sum(t.get("u_clicks", {}).values())
    unsubs = g("unsubscribes", "all")
    lines = [f"## Week {dates[0]} to {dates[-1]}", "",
             "| Email | Sends | Unique opens (approx.) | Open rate | Unique clicks | Click rate |",
             "|---|---:|---:|---:|---:|---:|"]
    for k, label in KINDS:
        s, o, c = g("sends", k), g("u_opens", k), g("u_clicks", k)
        if s or o or c:
            lines.append(f"| {label} | {s} | {o} | {pct(o, s)} | {c} | {pct(c, s)} |")
    lines.append(f"| **All** | **{sends_total}** | **{uo_total}** | **{pct(uo_total, sends_total)}** | **{uc_total}** | **{pct(uc_total, sends_total)}** |")
    lines.append("")
    if sends_total:
        checks = [("Open rate", uo_total / sends_total, TARGETS["open"], False, "> 35 %"),
                  ("Click rate", uc_total / sends_total, TARGETS["click"], False, "> 4 %"),
                  ("Unsubscribes per send", unsubs / sends_total, TARGETS["unsub"], True, "< 0.3 %")]
        lines.append("Targets: " + "; ".join(f"{name} {100 * r:.2f} % (target {tgt}): {mark(r, v, low)}"
                                             for name, r, v, low, tgt in checks) + ".")
    else:
        lines.append("Targets: no live sends this week (preview mode or nothing sent), so no rates.")
    refs = sum(int(n) for n in (referrals.get("counts") or {}).values()) if referrals else None
    lines += ["",
              f"- Unsubscribes: {unsubs} ({pct(unsubs, sends_total)} of sends)",
              f"- Bounces: {g('bounces', 'hard')} hard, {g('bounces', 'soft')} soft",
              "- Spam complaints: not reported by IONOS (check Gmail Postmaster Tools)",
              f"- Win-back: {g('keeps', 'winback')} kept; {int(stats.get('paused', 0))} paused in total",
              f"- Send failures: {sum(t.get('send_failures', {}).values())}",
              f"- Referrals (all time): {refs if refs is not None else 'n/a'}"
              + (f", {int(referrals.get('pending', 0))} pending" if referrals else ""),
              f"- Inactive totals: {int(stats.get('unsubscribed', 0))} unsubscribed, {int(stats.get('bounced', 0))} bounced",
              ""]
    return "\n".join(lines)


def main(argv=None, get=_get, today: _dt.date = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out-md", default="docs/EMAIL_METRICS.md")
    ap.add_argument("--summary", default="", help="file to append the section to (GITHUB_STEP_SUMMARY)")
    args = ap.parse_args(argv)
    today = today or _dt.datetime.now(IST).date()
    try:
        stats = get("ipob/v1/mail-stats")
    except Exception as e:
        print(f"[METRICS] mail-stats unavailable ({type(e).__name__}; ipob-mail 1.7.0 needed); nothing written")
        return 0
    try:
        referrals = get("ipob/v1/mail-referrals")
    except Exception:
        referrals = {}
    section = report(stats, referrals, today)
    md = Path(args.out_md)
    existing = md.read_text(encoding="utf-8") if md.exists() else HEADER
    heading = section.splitlines()[0]
    if heading in existing:
        print(f"[METRICS] {heading[3:]} already in {md}; not appended again")
    else:
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(existing.rstrip("\n") + "\n\n" + section, encoding="utf-8")
        print(f"[METRICS] appended {heading[3:]} to {md}")
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as f:
            f.write(section + "\n")
    print(section)
    return 0


if __name__ == "__main__":
    sys.exit(main())
