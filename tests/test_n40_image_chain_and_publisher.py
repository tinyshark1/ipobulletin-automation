import os
import urllib.request
import urllib.error
import io
import pytest
from PIL import Image

import media.scene_image_engine as SIE
from tools.push_ipo_data import dedup_near_duplicate_rows
from content.dedup import is_entity_match


class MockHTTPResponse(io.BytesIO):
    def __init__(self, data: bytes, content_type: str = "image/jpeg"):
        super().__init__(data)
        self.headers = {"Content-Type": content_type}

    def info(self):
        return self.headers


def _make_dummy_image_bytes(seed: int = 1) -> bytes:
    im = Image.new("RGB", (1200, 675), color=(50 + (seed * 17) % 150, 80 + (seed * 23) % 150, 100 + (seed * 29) % 150))
    buf = io.BytesIO()
    im.save(buf, format="JPEG")
    return buf.getvalue()


def test_cascade_gemini_to_cloudflare(monkeypatch, capsys, tmp_path):
    """Gemini 402/exhausted cascades cleanly to Cloudflare Workers AI."""
    dummy_jpeg = _make_dummy_image_bytes(seed=101)
    monkeypatch.setenv("CF_ACCOUNT_ID", "test_cf_acc")
    monkeypatch.setenv("CF_API_TOKEN", "test_cf_token")
    monkeypatch.setenv("GEMINI_API_KEY", "test_gemini_key")
    monkeypatch.delenv("HF_TOKEN", raising=False)

    monkeypatch.setattr(SIE, "_load_history", lambda: {"items": []})
    monkeypatch.setattr(SIE, "_gemini_generate", lambda p: (None, "HTTP 402 Payment Required"))

    def mock_urlopen(req, timeout=30):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert "cloudflare.com" in url
        return MockHTTPResponse(dummy_jpeg, "image/jpeg")

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    res = SIE.generate_scene_image("Test Sector Wrap Today", slug="test-cf", out_dir=tmp_path)
    assert res is not None
    assert "cloudflare" in res.get("model", "")
    captured = capsys.readouterr().out
    assert 'image_fallback: gemini -> cloudflare reason="HTTP 402 Payment Required"' in captured
    assert "image_provider=cloudflare" in captured


def test_cascade_cloudflare_to_huggingface(monkeypatch, capsys, tmp_path):
    """Gemini 402 -> Cloudflare 500 error cascades cleanly to Hugging Face."""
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
            raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, None)
        if "huggingface.co" in url:
            return MockHTTPResponse(dummy_jpeg, "image/jpeg")
        raise RuntimeError(f"Unexpected URL: {url}")

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen)

    res = SIE.generate_scene_image("Test Sector Wrap Today", slug="test-hf", out_dir=tmp_path)
    assert res is not None
    assert "huggingface" in res.get("model", "")
    captured = capsys.readouterr().out
    assert 'image_fallback: gemini -> cloudflare reason="HTTP 402 Payment Required"' in captured
    assert 'image_fallback: cloudflare -> huggingface reason="HTTP 500 Internal Server Error"' in captured
    assert "image_provider=huggingface" in captured


def test_cascade_huggingface_to_plinth(monkeypatch, capsys, tmp_path):
    """When all AI scene providers fail, generate_scene_image returns None,
    and the publisher fallback tier produces the 3D plinth composite."""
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

    # 1. generate_scene_image returns None so fallback tiers take over
    res = SIE.generate_scene_image("Test Sector Wrap Today", slug="test-plinth", out_dir=tmp_path)
    assert res is None

    # 2. featured_image fallback produces the 3D plinth asset
    from media.featured_image import get_or_generate_image
    import media.ndtv_plinth_engine as NPE
    monkeypatch.setattr(NPE, "generate_ndtv_plinth_composite",
                        lambda company_name, title, sector="general_retail", sentiment="NEUTRAL", layout_out=None: (
                            dummy_jpeg, "3D Concrete Plinth Composite", None
                        ))

    fb_path = get_or_generate_image("Test Sector Wrap Today", "IPOs", slug="test-plinth", is_ndtv_style=True)
    assert fb_path is not None
    assert fb_path.exists()


def test_missing_env_vars_skip_silently(monkeypatch):
    """Missing env keys skip silently in provider_plan without raising errors."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_IMAGE_API_KEY", raising=False)
    monkeypatch.delenv("CF_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("CF_API_TOKEN", raising=False)
    monkeypatch.setenv("HF_TOKEN", "hf_valid_token_xyz")

    history = {"items": []}
    plan = SIE.provider_plan(history)

    assert "gemini" in plan  # Gemini allowed by default as on main
    assert "cloudflare" not in plan  # Skipped silently when CF env vars are missing
    assert "huggingface" in plan  # Included when HF_TOKEN is present


def test_zero_secret_leakage_in_logs_and_exceptions(capsys, monkeypatch, tmp_path):
    """Bearer tokens and secret keys are never leaked to logs or exception strings."""
    secret_cf_token = "cf_super_secret_token_123456789"
    secret_hf_token = "hf_super_secret_token_987654321"

    monkeypatch.setenv("CF_ACCOUNT_ID", "acc_123")
    monkeypatch.setenv("CF_API_TOKEN", secret_cf_token)
    monkeypatch.setenv("HF_TOKEN", secret_hf_token)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_IMAGE_API_KEY", raising=False)

    monkeypatch.setattr(SIE, "_load_history", lambda: {"items": []})

    def mock_urlopen_leak(req, timeout=30):
        # Simulate an exception string that accidentally includes authorization header value
        raise urllib.error.HTTPError(
            req.full_url, 403,
            f"Forbidden: Bearer {secret_cf_token} is invalid for token {secret_hf_token}",
            {}, None
        )

    monkeypatch.setattr(urllib.request, "urlopen", mock_urlopen_leak)

    res = SIE.generate_scene_image("Secret Test IPO", slug="test-leak", out_dir=tmp_path)
    captured = capsys.readouterr().out

    assert secret_cf_token not in captured
    assert secret_hf_token not in captured
    assert "[REDACTED]" in captured


def test_ravita_engineering_does_not_match_maxwell_engineering():
    """Ravita Engineering and Maxwell Engineering are distinct companies."""
    assert not is_entity_match("Ravita Engineering", "Maxwell Engineering Solutions Limited")
    assert not is_entity_match("Ravita Engineering", "Maxwell Engineering")


def test_group_names_do_not_match():
    """Group companies sharing a conglomerate brand prefix must not match."""
    assert not is_entity_match("Tata Steel", "Tata Motors")
    assert not is_entity_match("Reliance Retail", "Reliance Power")
    assert not is_entity_match("Adani Power", "Adani Energy")
    # Legitimate company name variants of the same entity do match
    assert is_entity_match("Tata Motors Limited", "Tata Motors")
    assert is_entity_match("Adani Energy Solutions", "Adani Energy")


def test_bridge_dedup_merges_only_when_confirmed_details_agree():
    """Near duplicate rows merge ONLY when confirmed price, dates, and size all agree.
    Missing price, date, or size must NOT be treated as a match."""
    rows = [
        # Full confirmed details
        {
            "name": "Maxwell Engineering Solutions Limited",
            "price_band": "₹150 to ₹158",
            "issue_price": 158.0,
            "open_date": "2026-10-30",
            "close_date": "2026-11-03",
            "issue_size": "57.64",
            "status": "bidding"
        },
        # Same confirmed details with shorter name -> should merge into longer name
        {
            "name": "Maxwell Engineering",
            "price_band": "₹158",
            "issue_price": 158.0,
            "open_date": "2026-10-30",
            "close_date": "2026-11-03",
            "issue_size": "57.64",
            "status": "bidding"
        },
        # Missing dates and size -> must NOT merge!
        {
            "name": "Maxwell Engineering",
            "price_band": "₹158",
            "issue_price": 158.0,
            "open_date": "",
            "close_date": "",
            "issue_size": "",
            "status": "bidding"
        },
        # Different dates -> must NOT merge!
        {
            "name": "Maxwell Engineering Limited",
            "price_band": "₹158",
            "issue_price": 158.0,
            "open_date": "2026-11-05",
            "close_date": "2026-11-07",
            "issue_size": "57.64",
            "status": "bidding"
        },
        # Different company entirely -> must NOT merge!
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
    # The variant with matching confirmed details was merged into Maxwell Engineering Solutions Limited
    assert "Maxwell Engineering Solutions Limited" in names
    # The variant with missing dates/size stayed apart
    assert "Maxwell Engineering" in names
    # The variant with different dates stayed apart
    assert "Maxwell Engineering Limited" in names
    # Other company stayed apart
    assert "Other Company Limited" in names
    assert len(deduped) == 4


def test_living_article_updates_do_not_consume_new_post_quota(tmp_path):
    """Living-article updates do not consume new-post slots."""
    import json
    import datetime as _dt
    import content.publish_pace as PP
    now_ist = _dt.datetime.now(PP.IST)
    day = now_ist.date().isoformat()
    log_file = tmp_path / "publish_log.jsonl"
    entries = [
        {"at": f"{day}T08:15:00+05:30", "status": "regular", "title": "New IPO Article 1"},
        {"at": f"{day}T09:00:00+05:30", "status": "living-update", "title": "Lifecycle Update 1"},
        {"at": f"{day}T09:30:00+05:30", "status": "living-update", "title": "Lifecycle Update 2"},
        {"at": f"{day}T10:00:00+05:30", "status": "regular", "title": "New IPO Article 2"},
        {"at": f"{day}T10:30:00+05:30", "status": "living-update", "title": "Lifecycle Update 3"},
    ]
    with open(log_file, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e) + "\n")

    counts = PP.count_logged_today(now_ist, log=log_file)
    assert counts["new_posts"] == 2
    assert counts["living-update"] == 3
    assert counts["total"] == 5
    assert PP.new_posts_today(now_ist, log=log_file) == 2
    assert PP.updates_today(now_ist, log=log_file) == 3
