"""Tests for S1 fintech-editorial-writer skill and its wiring into article_generator.py and prepublish_gate.py."""
from pathlib import Path

from content import article_generator as AG
from quality import prepublish_gate as G

ROOT = Path(__file__).resolve().parents[1]
REPO_SKILL = ROOT / "skills" / "fintech-editorial-writer"
AGENT_SKILL = ROOT / ".agent" / "skills" / "fintech-editorial-writer"
REQUIRED_FILES = ("SKILL.md", "style_guide.md", "banned_phrases.txt", "article_template.md")


def test_skill_files_exist_and_stay_in_sync():
    for name in REQUIRED_FILES:
        repo_f = REPO_SKILL / name
        agent_f = AGENT_SKILL / name
        assert repo_f.is_file(), f"Missing {repo_f}"
        assert agent_f.is_file(), f"Missing {agent_f}"
        assert repo_f.read_text(encoding="utf-8") == agent_f.read_text(encoding="utf-8"), f"Out of sync: {name}"


def test_style_guide_and_banned_phrases_wired_into_generator():
    guide = AG.load_editorial_style_guide()
    banned = AG.load_banned_phrases()
    assert "800–1,200 words" in guide or "800 to 1,200 words" in guide
    assert "Team IPO Bulletin" in guide
    assert len(banned) >= 35
    assert "we recommend" in banned and "multibagger" in banned and "in conclusion" in banned
    assert "S1 FINTECH EDITORIAL WRITER STYLE GUIDE" in AG.SYSTEM_INSTRUCTION
    assert "STRICTLY BANNED PHRASES" in AG.SYSTEM_INSTRUCTION
    assert "800 to 1,200 words" in AG.SYSTEM_INSTRUCTION


def test_prepublish_gate_detects_banned_phrases_and_strips_filler():
    banned = G.load_skill_banned_phrases()
    assert len(banned) >= 35
    hits = G.find_banned_phrases("This IPO is a multibagger with guaranteed returns. In conclusion, buy now.")
    assert "multibagger" in hits and "guaranteed returns" in hits and "in conclusion" in hits

    cleaned, fixes = G.auto_fix("<p>In the dynamic world of finance, the company filed its DRHP. In conclusion, revenue grew 18%.</p>")
    assert "In the dynamic world of finance" not in cleaned
    assert "In conclusion" not in cleaned
    assert any("AI filler" in f for f in fixes)

    advice_hits = G.find_advice("Analysts call it a multibagger and jackpot IPO with 100% profit.")
    assert len(advice_hits) >= 2


def test_article_template_has_mandatory_sections_and_no_banned_claims():
    tpl = (REPO_SKILL / "article_template.md").read_text(encoding="utf-8")
    for required in (
        "ipo-direct-answer",
        "What to check before applying",
        "Frequently Asked Questions",
        "SEBI Compliance &amp; Statutory Disclaimer",
        "Sources referenced:",
        "tabular-nums",
    ):
        assert required in tpl, required
    for forbidden in ("Suitable For:", "Fact Checked & Verified", "7 primary institutional sources"):
        assert forbidden not in tpl
