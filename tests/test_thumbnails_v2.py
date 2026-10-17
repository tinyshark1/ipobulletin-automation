import pytest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from PIL import Image

from tools.generate_thumbnail_v2_samples import check_data_freshness

ROOT = Path(__file__).resolve().parent.parent
THUMBS_DIR = ROOT / "h-a-exchange" / "antigravity-notes" / "thumbs-v2"

IST = timezone(timedelta(hours=5, minutes=30))

SAMPLE_NAMES = [
    "sample_01_datacard_usdinr.webp",
    "sample_02_datacard_indices.webp",
    "sample_03_datacard_gmp_top5.webp",
    "sample_04_datacard_subscription.webp",
    "sample_05_press_photo_telecom.webp",
    "sample_06_press_photo_exchange.webp",
    "sample_07_ai_photoreal_rbi.webp",
    "sample_08_ai_photoreal_crude.webp",
    "sample_09_ai_photoreal_gold.webp",
    "sample_10_ai_photoreal_manufacturing.webp",
]


def test_all_10_webp_thumbnails_exist():
    """Ensure all 10 Thumbnail Strategy v2 WebP samples exist."""
    for name in SAMPLE_NAMES:
        p = THUMBS_DIR / name
        assert p.exists(), f"Missing thumbnail sample: {name}"


def test_thumbnail_dimensions_1600x900():
    """Ensure all 10 thumbnails are strictly 1600x900 (16:9 ratio)."""
    for name in SAMPLE_NAMES:
        p = THUMBS_DIR / name
        if not p.exists():
            continue
        with Image.open(p) as im:
            assert im.size == (1600, 900), f"{name} size is {im.size}, expected (1600, 900)"


def test_thumbnail_file_sizes_under_200kb():
    """Ensure all 10 thumbnails are strictly < 200 KB for Google Discover large image compliance."""
    for name in SAMPLE_NAMES:
        p = THUMBS_DIR / name
        if not p.exists():
            continue
        size_bytes = p.stat().st_size
        assert size_bytes < 200_000, f"{name} size is {size_bytes:,} bytes, exceeds 200 KB limit"


def test_data_card_refuses_stale_data_older_than_24h():
    """Verify data card rejects data older than 24h as requested by Claude 17 Oct review."""
    now = datetime.now(IST)

    # Fresh data (2 hours ago) -> passes
    fresh_time = now - timedelta(hours=2)
    assert check_data_freshness(fresh_time, max_age_hours=24.0) is True

    # Stale data (25 hours ago) -> raises ValueError
    stale_time = now - timedelta(hours=25)
    with pytest.raises(ValueError, match="exceeds 24.0h freshness limit"):
        check_data_freshness(stale_time, max_age_hours=24.0)


def test_gmp_data_card_neutral_wording_no_expected_gain():
    """Ensure GMP card code strictly uses neutral wording and bans promotional 'Expected Gain'."""
    script_path = ROOT / "tools" / "generate_thumbnail_v2_samples.py"
    code = script_path.read_text(encoding="utf-8")
    assert "Expected Gain" not in code, "Prohibited phrase 'Expected Gain' found in thumbnail generator script"
    assert "GMP-implied listing price (unofficial)" in code, "Neutral wording 'GMP-implied listing price (unofficial)' missing"
