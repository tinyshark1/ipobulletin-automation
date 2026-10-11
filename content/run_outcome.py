"""
Structured outcome of every publish run (publishing guarantee, item 1), so "runs succeed but publish nothing" is
visible. Each run appends one record to h-a-exchange/tracker.json under "run_outcomes" (newest first, last 60):

    published       a post went live (post ids listed)
    no_candidate    nothing to write: every story was stale, a duplicate, already listed, or failed validation
    held            an article was written but saved as a draft for review (reason given)
    api_error       the model or WordPress API failed (after retries)
    cap_reached     the daily cap is used up (normal)
    not_due         the hourly pace / minimum gap says wait (normal)
    outside_window  outside 07:00-23:00 IST (normal)
    failed          the run crashed or timed out before recording anything

The pipeline notes what happens while it runs (note_skip / note_draft / note_api_error / note_published) and
writes one record at the end (finish). The workflow records "not_due" etc. itself when the pace step skips the run,
and `finalize` records "failed" when a run ended without a record.

Recovery mode (item 2): after 2 consecutive empty runs (no_candidate / held / api_error / failed) inside the
publishing window, with today's count below the cap, the next run widens its search (run_pipeline.py).

    python3 -m content.run_outcome record --outcome not_due --reason "last post 12 min ago"
    python3 -m content.run_outcome finalize --status failure
    python3 -m content.run_outcome show

Stdlib only (the workflow calls it before any pip install).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
TRACKER = ROOT / "h-a-exchange" / "tracker.json"
IST = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
KEEP = 60
EMPTY = {"no_candidate", "held", "api_error", "failed"}          # a slot was due and nothing went live
NEUTRAL = {"not_due", "outside_window"}                          # nothing was due: ignored when counting
OUTCOMES = EMPTY | NEUTRAL | {"published", "cap_reached"}

_RUN: Dict = {}


def _reset() -> None:
    _RUN.clear()
    _RUN.update({"skips": [], "drafts": [], "api_errors": [], "published": [], "pace": "", "recovery": False,
                 "candidates": 0})


_reset()


def note_skip(reason: str) -> None:
    _RUN["skips"].append(str(reason)[:200])


def note_draft(wp_id, reason: str = "") -> None:
    _RUN["drafts"].append({"id": wp_id, "reason": str(reason)[:200]})


def note_api_error(what: str) -> None:
    _RUN["api_errors"].append(str(what)[:200])


def note_published(wp_id, title: str = "") -> None:
    _RUN["published"].append({"id": wp_id, "title": str(title)[:120]})


def note(key: str, value) -> None:
    _RUN[key] = value


def pace_outcome(why: str) -> str:
    """Outcome for a run the pace rules stopped: cap_reached / outside_window / not_due."""
    w = (why or "").lower()
    if "cap" in w and "reached" in w:
        return "cap_reached"
    if "outside the publishing window" in w:
        return "outside_window"
    return "not_due"


def _top(reasons: List[str], n: int = 3) -> List[str]:
    """Most frequent reasons, numbers stripped so '43 hours old' and '40 hours old' group together."""
    import re
    counts: Dict[str, int] = {}
    first: Dict[str, str] = {}
    for r in reasons:
        k = re.sub(r"\d+", "#", r)[:90]
        counts[k] = counts.get(k, 0) + 1
        first.setdefault(k, r)
    return [f"{first[k][:140]} (x{c})" if c > 1 else first[k][:140]
            for k, c in sorted(counts.items(), key=lambda kv: -kv[1])[:n]]


def classify(run: Optional[Dict] = None) -> tuple:
    """(outcome, reason) from what the run noted."""
    r = run or _RUN
    if r["published"]:
        return "published", ", ".join(f"#{p['id']}" for p in r["published"])
    if r["drafts"]:
        return "held", "; ".join(f"#{d['id']}: {d['reason']}" for d in r["drafts"])[:300]
    if not r["skips"] and not r["api_errors"]:
        if r["pace"]:
            return pace_outcome(r["pace"]), r["pace"]
        return "no_candidate", "no verified story and no fallback topic"
    if r["api_errors"] and len(r["skips"]) <= len(r["api_errors"]):     # generation failures log a skip too
        return "api_error", "; ".join(_top(r["api_errors"]))
    return "no_candidate", "; ".join(_top(r["skips"] + r["api_errors"]))


def _read(path: Path) -> Dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def outcomes(path: Path = None) -> List[Dict]:
    return list(_read(path or TRACKER).get("run_outcomes") or [])


def record(outcome: str, reason: str = "", details: Optional[Dict] = None, path: Path = None,
           now: _dt.datetime = None) -> Dict:
    """Appends one outcome (newest first) to tracker.json; never raises."""
    path = path or TRACKER
    now = (now or _dt.datetime.now(IST)).astimezone(IST)
    row = {"at": now.isoformat(timespec="seconds"), "outcome": outcome if outcome in OUTCOMES else "failed",
           "reason": (reason or "")[:300], "run_id": os.getenv("GITHUB_RUN_ID", ""),
           "run_number": os.getenv("GITHUB_RUN_NUMBER", ""), "event": os.getenv("GITHUB_EVENT_NAME", ""),
           "source": os.getenv("PUBLISH_SOURCE", "")}
    if details:
        row["details"] = details
    try:
        data = _read(path)
        rows = [row] + [r for r in (data.get("run_outcomes") or []) if not (row["run_id"] and r.get("run_id") == row["run_id"])]
        data["run_outcomes"] = rows[:KEEP]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[OUTCOME] not recorded ({type(e).__name__})")
    print(f"[OUTCOME] {row['outcome']}: {row['reason'][:160]}")
    return row


def _report_to_wp(outcome: str, reason: str = "", details: Optional[Dict] = None) -> bool:
    """Sends non-neutral outcomes to WordPress (/wp-json/ipob-publisher/v1/outcome); never raises."""
    if outcome in NEUTRAL or os.getenv("SLOT_REPORTS", "on").lower() == "off":
        return False
    try:
        from content import slot_control
        try:
            from content.text_spend_guard import RUN_TOKENS
            tokens = int(RUN_TOKENS.get("total", 0))
        except Exception:
            tokens = 0
        reported = f"[tokens={tokens}] {reason}" if tokens else reason      # first: reasons are cut at 300 chars
        posts = (details or {}).get("posts", [])
        return slot_control.report(outcome, reported, extra={"posts": posts,
                                                             "run": os.getenv("GITHUB_RUN_NUMBER", "")})
    except Exception:
        return False


def finish(path: Path = None, now: _dt.datetime = None) -> Dict:
    """Records what this run noted (called once at the end of run_pipeline.run)."""
    outcome, reason = classify()
    details = {"skipped": len(_RUN["skips"]), "drafts": [d["id"] for d in _RUN["drafts"]],
               "api_errors": len(_RUN["api_errors"]), "recovery": bool(_RUN.get("recovery")),
               "candidates": _RUN.get("candidates", 0)}
    if _RUN["published"]:
        details["posts"] = [p["id"] for p in _RUN["published"]]
    row = record(outcome, reason, details, path, now)
    _report_to_wp(outcome, reason, details)
    return row


def recorded_this_run(path: Path = None) -> bool:
    rid = os.getenv("GITHUB_RUN_ID", "")
    return bool(rid) and any(r.get("run_id") == rid for r in outcomes(path))


def _in_window(t: _dt.datetime) -> bool:
    start = int(os.getenv("PUBLISH_START_HOUR") or 7)
    end = int(os.getenv("PUBLISH_END_HOUR") or 23)
    return start <= t.astimezone(IST).hour < end


def empty_streak(rows: List[Dict], now: _dt.datetime = None, hours: float = 6.0) -> int:
    """Consecutive empty runs (newest first) inside the window and the last `hours`, up to the last post."""
    now = (now or _dt.datetime.now(IST)).astimezone(IST)
    n = 0
    for r in rows:
        try:
            at = _dt.datetime.fromisoformat(r["at"])
        except (KeyError, ValueError):
            continue
        if (now - at).total_seconds() > hours * 3600 or at.date() != now.date():
            break
        o = r.get("outcome")
        if o in NEUTRAL or not _in_window(at):
            continue
        if o in EMPTY:
            n += 1
            continue
        break                                                  # published / cap_reached ends the streak
    return n


def recovery_due(now: _dt.datetime = None, path: Path = None, below_cap: bool = True) -> bool:
    """Item 2: 2 consecutive empty runs inside the window (below the cap) -> this run is a recovery run."""
    now = (now or _dt.datetime.now(IST)).astimezone(IST)
    if os.getenv("RECOVERY_MODE", "").lower() in ("off", "0", "false"):
        return False
    if os.getenv("RECOVERY_MODE", "").lower() in ("on", "1", "true", "force"):
        return True
    return below_cap and _in_window(now) and empty_streak(outcomes(path), now) >= 2


def summary_lines(n: int = 3, path: Path = None) -> List[str]:
    """Last n outcomes as one line each, for alerts."""
    out = []
    for r in outcomes(path)[:n]:
        src = f", {r['source']}" if r.get("source") else ""
        out.append(f"{r.get('at', '?')[:16].replace('T', ' ')} IST run #{r.get('run_number') or '?'} "
                   f"({r.get('event') or '?'}{src}): {r.get('outcome')} - {r.get('reason', '')[:200]}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("--outcome", required=True)
    rec.add_argument("--reason", default="")
    rec.add_argument("--from-pace", action="store_true", help="derive the outcome from --reason (pace text)")
    fin = sub.add_parser("finalize")
    fin.add_argument("--status", default="")
    sub.add_parser("show")
    a = ap.parse_args(argv)
    if a.cmd == "record":
        out = pace_outcome(a.reason) if a.from_pace else a.outcome
        row = record(out, a.reason)
        _report_to_wp(row["outcome"], row["reason"])
    elif a.cmd == "finalize":
        if not recorded_this_run():
            reason = f"run ended ({a.status or 'unknown status'}) without recording an outcome; see the run log"
            row = record("failed", reason)
            _report_to_wp(row["outcome"], row["reason"])
    else:
        print("\n".join(summary_lines(10)) or "no outcomes recorded yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
