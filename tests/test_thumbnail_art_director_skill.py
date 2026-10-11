"""Unit tests for S4 thumbnail-art-director skill files and rules."""
from pathlib import Path

from media import scene_image_engine as S

ROOT = Path(__file__).resolve().parent.parent
AGENT_SKILL_DIR = ROOT / ".agent" / "skills" / "thumbnail-art-director"
REPO_SKILL_DIR = ROOT / "skills" / "thumbnail-art-director"


def test_thumbnail_art_director_skill_files_exist_and_mirror():
    for fname in ("SKILL.md", "scene_audit_guide.md"):
        a = AGENT_SKILL_DIR / fname
        r = REPO_SKILL_DIR / fname
        assert a.exists(), f"Missing {a}"
        assert r.exists(), f"Missing {r}"
        assert a.read_text(encoding="utf-8") == r.read_text(encoding="utf-8"), f"Mismatch in {fname}"


def test_thumbnail_art_director_story_tag_format():
    assert S.story_tag("Reliance Jio Platforms", "Reliance Jio Platforms IPO: GMP Trends", "gmp", "NEUTRAL") == "RELIANCE JIO PLATFORMS · GMP"
    assert S.story_tag("Black Opal Consultants", "Black Opal Consultants IPO Allotment", "allotment", "POSITIVE") == "BLACK OPAL CONSULTANTS · IPO ALLOTMENT"
