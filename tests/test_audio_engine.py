import pytest
from pathlib import Path
from audio.tts_engine import (
    clean_text_for_speech,
    check_budget_allowance,
    MONTHLY_FREE_CHAR_CAP,
    generate_post_audio,
)
from audio.schema import (
    seconds_to_iso8601_duration,
    build_audio_object_schema,
    render_audio_schema_script_tag,
)
from audio.player_component import render_audio_player_html


def test_clean_text_for_speech():
    html = (
        "<p>Tata Capital IPO issue size is ₹4,500 cr with a price band of ₹200-210.</p>"
        "<div class='box'><p>Grey market premium jumped 15%.</p></div>"
    )
    cleaned = clean_text_for_speech(html)
    assert "Tata Capital IPO" in cleaned
    assert "Rupees 4,500 crore" in cleaned
    assert "<p>" not in cleaned
    assert "<div>" not in cleaned


def test_budget_guard_limits(tmp_path, monkeypatch):
    import audio.tts_engine as TE
    monkeypatch.setattr(TE, "USAGE_FILE", tmp_path / "tts_usage.json")

    # 1. Under cap: allowed
    ok, msg = TE.check_budget_allowance(5000)
    assert ok
    assert "Within budget" in msg

    # 2. Exceeding 1M chars: blocked by budget guard
    ok, msg = TE.check_budget_allowance(1_050_000)
    assert not ok
    assert "Monthly free limit reached" in msg

    # 3. Explicit override allowed
    ok, msg = TE.check_budget_allowance(1_050_000, allow_overage=True)
    assert ok


def test_seconds_to_iso8601_duration():
    assert seconds_to_iso8601_duration(60) == "PT1M"
    assert seconds_to_iso8601_duration(185) == "PT3M5S"
    assert seconds_to_iso8601_duration(45) == "PT45S"


def test_audio_object_schema():
    schema = build_audio_object_schema(
        post_title="Tata Capital IPO Analysis",
        audio_url="https://ipobulletin.com/wp-content/uploads/audio/tata-capital.mp3",
        duration_seconds=210,
        description="Comprehensive audio briefing on Tata Capital valuation and GMP.",
        language="en-IN"
    )
    assert schema["@type"] == "AudioObject"
    assert schema["duration"] == "PT3M30S"
    assert schema["contentUrl"] == "https://ipobulletin.com/wp-content/uploads/audio/tata-capital.mp3"
    assert schema["inLanguage"] == "en-IN"
    assert "IPO Bulletin" in schema["publisher"]["name"]

    script_tag = render_audio_schema_script_tag(schema)
    assert '<script type="application/ld+json">' in script_tag
    assert "AudioObject" in script_tag


def test_player_component_features():
    html = render_audio_player_html(
        post_id=5800,
        audio_url="https://ipobulletin.com/audio/sample.mp3",
        title="Sample IPO Brief",
        duration_seconds=150,
        text_content="Sample text for fallback speech"
    )
    # 1. Accessible container and ID
    assert 'id="ipob-audio-5800"' in html
    assert 'class="ipob-audio-player"' in html

    # 2. Controls present
    assert 'class="ipob-btn ipob-btn-primary ipob-play-toggle"' in html
    assert 'title="Rewind 15 seconds"' in html
    assert 'title="Fast forward 15 seconds"' in html
    assert 'class="ipob-select ipob-speed-select"' in html
    assert 'class="ipob-select ipob-voice-select"' in html

    # 3. Speeds available: 0.75x to 2.0x
    assert 'value="0.75"' in html
    assert 'value="1.25"' in html
    assert 'value="2.0"' in html

    # 4. LocalStorage persistence and fallback
    assert "localStorage.getItem('ipob_audio_speed')" in html
    assert "localStorage.getItem('ipob_audio_voice')" in html
    assert "'speechSynthesis' in window" in html
