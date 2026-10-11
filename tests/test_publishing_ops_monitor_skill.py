"""Unit tests for S5 publishing-ops-monitor skill files and L1/L3 diagnostics."""
import datetime as _dt
from pathlib import Path

from cloud import run_job
from content import run_outcome as ro

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "publishing-ops-monitor"
REPO_SKILL_DIR = ROOT / "skills" / "publishing-ops-monitor"


def test_publishing_ops_monitor_skill_files_exist_and_mirror():
    for fname in ("SKILL.md", "ops_triage_runbook.md"):
        a = AGENT_SKILL_DIR / fname
        r = REPO_SKILL_DIR / fname
        assert a.exists(), f"Missing {a}"
        assert r.exists(), f"Missing {r}"
        assert a.read_text(encoding="utf-8") == r.read_text(encoding="utf-8"), f"Mismatch in {fname}"


def test_publishing_ops_monitor_l1_and_l3_checks():
    assert ro.pace_outcome("daily cap 10 reached") == "cap_reached"
    assert ro.pace_outcome("outside the publishing window 07:00-23:00") == "outside_window"
    early = _dt.datetime(2026, 10, 11, 8, 15, tzinfo=run_job.IST)
    go, why, attempts = run_job.check(early, get=lambda p, auth=False: [])
    assert not go and "too early in the slot" in why and attempts == 0
