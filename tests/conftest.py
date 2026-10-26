"""Shared test setup: never reach WordPress for the mail link secret during tests."""
import pytest

from mailer import settings as _settings

REAL_FETCH_LINK_SECRET = _settings._fetch_link_secret


@pytest.fixture(autouse=True)
def _no_remote_link_secret(monkeypatch):
    from mailer import settings
    monkeypatch.setattr(settings, "_fetch_link_secret", lambda: "")
    settings._LINK_SECRET_CACHE.clear()
    yield
    settings._LINK_SECRET_CACHE.clear()


@pytest.fixture(autouse=True)
def _no_remote_tracking_check(monkeypatch):
    """Click tracking off unless a test turns it on (it would otherwise ask WordPress for the plugin version)."""
    from mailer import track
    track._CACHE.clear()
    track._CACHE["on"] = False
    yield
    track._CACHE.clear()


@pytest.fixture(autouse=True)
def _no_remote_send_stats(monkeypatch):
    """Send counts go to a list instead of WordPress (tests can read mailer.stats.RECORDED)."""
    from mailer import stats
    stats.RECORDED = []
    monkeypatch.setattr(stats, "record_sends", lambda kind, counts, **kw: stats.RECORDED.append((kind, counts.get("sent", 0))) or True)
    yield


@pytest.fixture(autouse=True)
def _no_remote_logo_lookup(monkeypatch):
    """No Wikimedia Commons search in tests unless a test injects its own lookup."""
    monkeypatch.setenv("LOGO_LOOKUP", "off")
    yield


@pytest.fixture(autouse=True)
def _no_remote_live_check(monkeypatch):
    """The send-time "still published?" check (mailer.brief.live_only) does not reach WordPress in tests: the stub
    answers "unavailable", so the collected stories are kept. Tests of live_only pass their own fetch."""
    from mailer import brief
    monkeypatch.setattr(brief, "LIVE_FETCH", lambda url: None)
    yield


@pytest.fixture(autouse=True)
def _no_remote_scene_vision(monkeypatch):
    """Never call Gemini Vision across the network during tests unless a test enables it."""
    monkeypatch.setenv("SCENE_VISION_CHECK", "off")
    yield
