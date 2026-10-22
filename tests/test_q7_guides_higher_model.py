import json
import os
import pytest
from pathlib import Path
from quality.sebi_quality_gate import verify_sebi_rules
import config

DRY_RUN_DIR = Path('data/guides_dry_run')

def test_dry_run_draft_files_exist():
    assert DRY_RUN_DIR.exists(), "data/guides_dry_run/ directory must exist"
    g1 = DRY_RUN_DIR / "how_ipo_allotment_works.json"
    g2 = DRY_RUN_DIR / "reading_a_drhp_10_things.json"
    summary = DRY_RUN_DIR / "q7_dry_run_summary.json"

    assert g1.exists(), f"{g1} must exist"
    assert g2.exists(), f"{g2} must exist"
    assert summary.exists(), f"{summary} must exist"

def test_guides_content_depth_and_structure():
    with open(DRY_RUN_DIR / "how_ipo_allotment_works.json", "r", encoding="utf-8") as f:
        g1 = json.load(f)
    with open(DRY_RUN_DIR / "reading_a_drhp_10_things.json", "r", encoding="utf-8") as f:
        g2 = json.load(f)

    # Word counts > 800 words
    assert g1["word_count"] >= 800, f"Guide 1 word count too low: {g1['word_count']}"
    assert g2["word_count"] >= 800, f"Guide 2 word count too low: {g2['word_count']}"

    # Model matches config registry
    expected_model = config.MODELS.get("writer", "gemini-3.8-flash")
    assert g1["model_used"] == expected_model
    assert g2["model_used"] == expected_model

    # Check statutory citations
    assert "SEBI (Issue of Capital and Disclosure Requirements) Regulations" in g1["html"]
    assert "Regulation 253(1)" in g1["html"]
    assert "T+3" in g1["html"]
    assert "Companies Act, 2013" in g2["html"]
    assert "Schedule VI" in g2["html"]
    assert "WACA" in g2["html"]

def test_guides_pass_q6_sebi_gate():
    with open(DRY_RUN_DIR / "how_ipo_allotment_works.json", "r", encoding="utf-8") as f:
        g1 = json.load(f)
    with open(DRY_RUN_DIR / "reading_a_drhp_10_things.json", "r", encoding="utf-8") as f:
        g2 = json.load(f)

    ok1, reason1, _ = verify_sebi_rules(g1["title"], g1["html"], category=g1["category"])
    assert ok1 is True, f"Guide 1 failed SEBI gate: {reason1}"

    ok2, reason2, _ = verify_sebi_rules(g2["title"], g2["html"], category=g2["category"])
    assert ok2 is True, f"Guide 2 failed SEBI gate: {reason2}"

def test_spend_summary_within_one_dollar_cap():
    with open(DRY_RUN_DIR / "q7_dry_run_summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)

    assert summary["model"] == "gemini-3.8-flash"
    assert summary["guides_count"] == 2
    assert summary["total_tokens"] > 5000
    assert summary["total_cost_usd"] < 1.00, f"Cost exceeded $1.00 cap: ${summary['total_cost_usd']}"
    assert summary["spend_under_week_cap_1_dollar"] is True
    assert summary["all_passed_q6_gate"] is True
