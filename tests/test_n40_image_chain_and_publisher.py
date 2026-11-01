import io
import json
import os
import random
import urllib.error
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from PIL import Image

import media.scene_image_engine as SIE
from content.dedup import is_entity_match
from tools.push_ipo_data import dedup_near_duplicate_rows
import content.publish_pace as PACE


def _make_dummy_image_bytes(seed: int = 1) -> bytes:
    buf = io.BytesIO()
    rng = random.Random(seed)
    im = Image.new("RGB", (1200, 675), color=(rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255)))
    # Draw varied diagonal pixels so dhash is unique
    px = im.load()
    for x in range(1200):
        px[x, x % 675] = (rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255))
    im.save(buf, format="JPEG")
    return buf.getvalue()


class MockHTTPResponse:
    def __init__(self, data: bytes, status: int = 200, content_type: str = "image/jpeg"):
        self.data = data
        self.status = status
        self.headers = {"Content-Type": content_type}

    def read(self):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


def test_cascade_gemini_to_cloudflare(monkeypatch, capsys, tmp_path):
    """Gemini 402 -> Cloudflare succeeds."""
    dummy_jpeg = _make_dummy_image_bytes(seed=101)
    monkeypatch.setenv("CF_ACCOUNT_ID", "test_cf_acc")
    monkeypatch.setenv("CF_API_TOKEN", "test_cf_token")
    monkeypatch.setenv("GEMINI_API_KEY", "test_gemini_key")
    monkeypatch.setenv("SCENE_MAX_PER_DAY", "16")

    # Mock empty history so dHash distance check never flags collisions
    monkeypatch.setattr(SIE, "_load_history", lambda: {"items": []})

    def mock_gemini(prompt):
        return None, "HTTP 402 Payment Required"

    import base64
    b64_img = base64.b64encode(dummy_jpeg).decode("utf-8")
    cf_resp_json = json.dumps({
        "success": True,
        "result": {"image": b64_img},
        "errors": []
    }).encode("utf-8")

    def mock_urlopen(req, timeout=30):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if "cloudflare.com" in url:
            return MockHTTPResponse(cf_resp_json, 200, "application/json")
        raise urllib.error.HTTPError(url, 402, "Payment Required", {}, None)

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)
    monkeypatch.setattr(SIE, "_gemini_generate", mock_gemini)

    res = SIE.generate_scene_image("Test Company IPO Analysis", slug="test-cf", out_dir=tmp_path)
    assert res is not None
    assert "cloudflare" in res.get("model", "").lower()

    captured = capsys.readouterr().out
    assert 'image_fallback: gemini -> cloudflare reason="HTTP 402 Payment Required"' in captured
    assert "image_provider=cloudflare" in captured


def test_cascade_cloudflare_to_huggingface(monkeypatch, capsys, tmp_path):
    """Gemini 402 -> Cloudflare 429 -> Hugging Face succeeds."""
    dummy_jpeg = _make_dummy_image_bytes(seed=202)
    monkeypatch.setenv("CF_ACCOUNT_ID", "test_cf_acc")
    monkeypatch.setenv("CF_API_TOKEN", "test_cf_token")
    monkeypatch.setenv("HF_TOKEN", "test_hf_token")
    monkeypatch.setenv("GEMINI_API_KEY", "test_gemini_key")

    monkeypatch.setattr(SIE, "_load_history", lambda: {"items": []})
    monkeypatch.setattr(SIE, "_gemini_generate", lambda p: (None, "HTTP 402 Payment Required"))

    def mock_urlopen(req, timeout=30):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if "cloudflare.com" in url:
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
        if "huggingface.co" in url:
            return MockHTTPResponse(dummy_jpeg, 200, "image/jpeg")
        raise RuntimeError("Unexpected URL")

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    res = SIE.generate_scene_image("Test Logistics IPO Opens", slug="test-hf", out_dir=tmp_path)
    assert res is not None
    assert "huggingface" in res.get("model", "").lower()

    captured = capsys.readouterr().out
    assert 'image_fallback: gemini -> cloudflare reason="HTTP 402 Payment Required"' in captured
    assert 'image_fallback: cloudflare -> huggingface reason="HTTP 429 Too Many Requests"' in captured
    assert "image_provider=huggingface" in captured


def test_cascade_huggingface_to_plinth(monkeypatch, capsys, tmp_path):
    """Gemini 402 -> Cloudflare 500 -> HF 402 -> Plinth fallback."""
    dummy_jpeg = _make_dummy_image_bytes(seed=303)
    monkeypatch.setenv("CF_ACCOUNT_ID", "test_cf_acc")
    monkeypatch.setenv("CF_API_TOKEN", "test_cf_token")
    monkeypatch.setenv("HF_TOKEN", "test_hf_token")
    monkeypatch.setenv("GEMINI_API_KEY", "test_gemini_key")

    monkeypatch.setattr(SIE, "_load_history", lambda: {"items": []})
    monkeypatch.setattr(SIE, "_gemini_generate", lambda p: (None, "HTTP 402 Payment Required"))

    def mock_urlopen(req, timeout=30):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if "cloudflare.com" in url:
            raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, None)
        if "huggingface.co" in url:
            raise urllib.error.HTTPError(url, 402, "Payment Required", {}, None)
        raise RuntimeError("Unexpected URL")

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    # Mock ndtv plinth engine
    import media.ndtv_plinth_engine as NPE
    monkeypatch.setattr(NPE, "generate_ndtv_plinth_composite",
                        lambda company_name, title, sector="general_retail", sentiment="NEUTRAL", layout_out=None: (
                            dummy_jpeg, "3D Concrete Plinth Composite", None
                        ))

    res = SIE.generate_scene_image("Test Sector Wrap Today", slug="test-plinth", out_dir=tmp_path)
    assert res is not None
    assert "plinth" in res.get("model", "").lower()

    captured = capsys.readouterr().out
    assert 'image_fallback: huggingface -> plinth reason="HTTP 402 Payment Required"' in captured
    assert "image_provider=plinth" in captured


def test_missing_env_vars_skip_silently(monkeypatch):
    """Missing env keys skip silently in provider_plan."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_IMAGE_API_KEY", raising=False)
    monkeypatch.delenv("CF_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CF_API_TOKEN", raising=False)
    monkeypatch.setenv("HF_TOKEN", "hf_valid_token_xyz")

    history = {"items": []}
    plan = SIE.provider_plan(history)

    # Gemini and Cloudflare should be skipped silently without error
    assert "gemini" not in plan
    assert "cloudflare" not in plan
    assert "huggingface" in plan
    assert "plinth" in plan


def test_zero_secret_leakage_in_logs_and_exceptions(monkeypatch, capsys):
    """Tokens and keys must never appear in logs or error messages."""
    secret_gemini = "AIzaSySecretGeminiKey1234567890"
    secret_cf = "CFSecretToken9876543210abcdef"
    secret_hf = "hf_SecretHuggingFaceTokenAlphaBetaGamma"

    monkeypatch.setenv("GEMINI_API_KEY", secret_gemini)
    monkeypatch.setenv("CF_API_TOKEN", secret_cf)
    monkeypatch.setenv("HF_TOKEN", secret_hf)

    # Test redaction function directly
    raw_error = f"Error with Bearer {secret_cf} and token {secret_gemini} and {secret_hf}"
    redacted = SIE._redact_secrets(raw_error)
    assert secret_gemini not in redacted
    assert secret_cf not in redacted
    assert secret_hf not in redacted
    assert "[REDACTED]" in redacted

    # Test fallback logging redacts
    SIE._log_fallback("cloudflare", "huggingface", f"Failed auth with {secret_cf}")
    captured = capsys.readouterr().out
    assert secret_cf not in captured
    assert "[REDACTED]" in captured


def test_ravita_engineering_does_not_match_maxwell_engineering():
    """Uniqueness & living article matching must require same entity, not generic words like Engineering."""
    assert is_entity_match("Ravita Engineering", "Maxwell Engineering Solutions Limited") is False
    assert is_entity_match("Ravita Engineering Limited", "Maxwell Engineering Limited") is False
    assert is_entity_match("Maxwell Engineering", "Maxwell Engineering Solutions Limited") is True
    assert is_entity_match("Maxwell Engineering", "Maxwell Engineering") is True


def test_bridge_dedup_merges_maxwell_duplicate_rows():
    """Near duplicate rows with matching price, dates, and size merge into the longer name."""
    rows = [
        {
            "name": "Maxwell Engineering Solutions Limited",
            "price_band": "₹150 to ₹158",
            "issue_price": 158.0,
            "open_date": "2026-10-30",
            "close_date": "2026-11-03",
            "issue_size": "57.64",
            "status": "bidding"
        },
        {
            "name": "Maxwell Engineering",
            "price_band": "₹158",
            "issue_price": 158.0,
            "open_date": "",
            "close_date": "",
            "issue_size": "",
            "status": "bidding"
        },
        {
            "name": "Other Company Limited",
            "price_band": "₹158",
            "issue_price": 158.0,
            "open_date": "2026-10-30",
            "close_date": "2026-11-03",
            "issue_size": "100.0",
            "status": "bidding"
        }
    ]

    deduped = dedup_near_duplicate_rows(rows)
    names = [r["name"] for r in deduped]
    assert "Maxwell Engineering" not in names
    assert "Maxwell Engineering Solutions Limited" in names
    assert "Other Company Limited" in names
    assert len(deduped) == 2


def test_living_article_updates_do_not_consume_new_post_quota(tmp_path, monkeypatch):
    """Living-article updates must not block new posts from being published in new-post slots."""
    log_file = tmp_path / "publish_log.jsonl"
    db_file = tmp_path / "published.db"

    # Create 3 living-article updates in today's log
    import datetime as _dt
    now_ist = _dt.datetime(2026, 11, 1, 12, 0, tzinfo=PACE.IST)
    today_str = now_ist.date().isoformat()

    with open(log_file, "w", encoding="utf-8") as f:
        for i in range(3):
            entry = {"at": f"{today_str}T10:0{i}:00+05:30", "wp_id": 5000 + i, "title": f"Update {i}", "status": "living-update"}
            f.write(json.dumps(entry) + "\n")

    # Set MAX_NEW_POSTS=8, DAILY_POST_CAP=14
    monkeypatch.setenv("MAX_NEW_POSTS", "8")
    monkeypatch.setenv("DAILY_POST_CAP", "14")
    monkeypatch.setenv("PUBLISH_START_HOUR", "7")
    monkeypatch.setenv("PUBLISH_END_HOUR", "21")

    # Slot at 12:00 IST is a NEW slot (hour 12 in SLOT_TIMETABLE has type "new")
    mode, why = PACE.slot(now=now_ist, db=db_file, log=log_file)
    assert mode == "regular", f"Expected 'regular' slot for hour 12:00 IST, got {mode} ({why})"
    assert "new posts today" in why
