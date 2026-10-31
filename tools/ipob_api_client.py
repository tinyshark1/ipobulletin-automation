"""IPO Bulletin API Client.

Stdlib-only HTTP client for reading IPO, GMP, allotment, and accuracy metrics
from https://api.ipobulletin.com (or IPOB_API_BASE).
"""
from __future__ import annotations

import json
import logging
import os
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional

logger = logging.getLogger("ipob_api_client")

DEFAULT_BASE_URL = "https://api.ipobulletin.com"
USER_AGENT = "ipobulletin-push/1"
TIMEOUT_SECONDS = 20
MAX_RETRIES = 2


def _get_base_url() -> str:
    return os.getenv("IPOB_API_BASE", DEFAULT_BASE_URL).rstrip("/")


def _get_api_key() -> Optional[str]:
    return os.getenv("IPOB_API_KEY")


def _get(path: str) -> Optional[Dict[str, Any]]:
    """Perform a GET request with up to MAX_RETRIES retries.
    
    Returns the parsed JSON dictionary on success, or None on failure. Never raises.
    """
    base = _get_base_url()
    url = f"{base}/{path.lstrip('/')}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    api_key = _get_api_key()
    if api_key:
        headers["X-API-Key"] = api_key

    for attempt in range(MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
                if 200 <= resp.status < 300:
                    raw = resp.read().decode("utf-8", errors="replace")
                    return json.loads(raw)
                logger.warning("[API] GET %s returned HTTP %s (attempt %s/%s)", path, resp.status, attempt + 1, MAX_RETRIES + 1)
        except urllib.error.HTTPError as e:
            logger.warning("[API] HTTPError %s for %s: %s (attempt %s/%s)", e.code, path, e.reason, attempt + 1, MAX_RETRIES + 1)
        except urllib.error.URLError as e:
            logger.warning("[API] URLError for %s: %s (attempt %s/%s)", path, e.reason, attempt + 1, MAX_RETRIES + 1)
        except json.JSONDecodeError as e:
            logger.warning("[API] Invalid JSON from %s: %s", path, e)
            return None
        except Exception as e:
            logger.warning("[API] Unexpected error fetching %s: %s (%s)", path, type(e).__name__, e)

        if attempt < MAX_RETRIES:
            time.sleep(0.5 * (attempt + 1))

    return None


def fetch_site_bundle() -> Optional[Dict[str, Any]]:
    """Fetch complete site bundle (/api/v1/site-bundle)."""
    return _get("/api/v1/site-bundle")


def fetch_all_ipos() -> Optional[Dict[str, Any]]:
    """Fetch all IPOs (/api/v1/ipos)."""
    return _get("/api/v1/ipos")


def fetch_upcoming() -> Optional[Dict[str, Any]]:
    """Fetch upcoming IPOs (/api/v1/ipos/upcoming)."""
    return _get("/api/v1/ipos/upcoming")


def fetch_gmp() -> Optional[Dict[str, Any]]:
    """Fetch live GMP quotes (/api/v1/gmp)."""
    return _get("/api/v1/gmp")


def fetch_allotment() -> Optional[Dict[str, Any]]:
    """Fetch allotment status items (/api/v1/allotment)."""
    return _get("/api/v1/allotment")


def fetch_accuracy() -> Optional[Dict[str, Any]]:
    """Fetch GMP prediction accuracy track record (/api/v1/accuracy)."""
    return _get("/api/v1/accuracy")


def health() -> Optional[Dict[str, Any]]:
    """Check API health (/jobs/health)."""
    return _get("/jobs/health")
