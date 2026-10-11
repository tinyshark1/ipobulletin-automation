"""Unit tests for S2 ipo-fact-checker skill files and core fact-checking gates."""
import datetime as _dt
from pathlib import Path

from quality import publish_rules as rules

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "ipo-fact-checker"
REPO_SKILL_DIR = ROOT / "skills" / "ipo-fact-checker"


def test_ipo_fact_checker_skill_files_exist_and_mirror():
    for fname in ("SKILL.md", "fact_check_checklist.md"):
        a = AGENT_SKILL_DIR / fname
        r = REPO_SKILL_DIR / fname
        assert a.exists(), f"Missing {a}"
        assert r.exists(), f"Missing {r}"
        assert a.read_text(encoding="utf-8") == r.read_text(encoding="utf-8"), f"Mismatch in {fname}"


def test_ipo_fact_checker_gates_block_already_listed_and_ungrounded_dates():
    reg = {
        "companies": [
            {"name": "Hexaware Technologies Limited", "symbol": "HEXAWARE", "exchange": "NSE", "listing_date": "2025-02-19"}
        ]
    }
    ok, why = rules.check_not_already_listed(
        "Hexaware Technologies IPO: Price Band & Issue Dates",
        "<p>Hexaware opens for subscription next week.</p>",
        "Hexaware Technologies",
        "IPO News & Analysis",
        today=_dt.date(2026, 10, 11),
        reg=reg,
    )
    assert not ok and "already listed" in why

    ok_d, why_d = rules.check_dates_grounded(
        "Acme Unlisted IPO Opens on 18 October",
        "<p>The issue opens on 18 October 2026 and closes on 21 October 2026.</p>",
        "IPO News & Analysis",
        item={"source": "Livemint", "ground_truth_snippets": ["Acme Unlisted plans a public issue."]},
        links={},
    )
    assert not ok_d and "18 Oct" in why_d
