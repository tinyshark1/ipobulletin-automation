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
