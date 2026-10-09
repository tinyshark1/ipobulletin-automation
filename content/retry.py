"""
Retries with backoff for transient API errors (publishing guarantee, item 3): Gemini / Vertex, Claude and the
WordPress REST API. Only errors that can succeed on a second try are retried (429, 5xx, timeouts, dropped
connections, "UNAVAILABLE" / "RESOURCE_EXHAUSTED" / "overloaded"); a 400 / 401 / 403 / 404 fails at once.
A model that still fails after its retries is remembered for the rest of the run (`skip_model`), so later
articles go straight to the backup model instead of paying the retries again.
"""
from __future__ import annotations

import socket
import time
import urllib.error
from typing import Callable, Iterable, Set, TypeVar

T = TypeVar("T")
TRANSIENT_CODES = {408, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529}   # 529: Claude overloaded
TRANSIENT_WORDS = ("unavailable", "resource_exhausted", "deadline_exceeded", "overloaded", "timed out", "timeout",
                   "temporarily", "try again", "connection reset", "connection aborted", "remote end closed",
                   "internal error", "bad gateway", "service unavailable", "too many requests", "rate limit",
                   " 429", " 500", " 502", " 503", " 504", "429 ", "500 ", "502 ", "503 ", "504 ")
DELAYS = (2.0, 6.0)                 # seconds before the 2nd and 3rd attempt
_FAILED_MODELS: Set[str] = set()


def is_transient(exc: BaseException) -> bool:
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code in TRANSIENT_CODES
    if isinstance(exc, (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError)):
        return True
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if isinstance(code, int):
        return code in TRANSIENT_CODES
    text = f" {exc} ".lower()
    return any(w in text for w in TRANSIENT_WORDS)


def call(fn: Callable[[], T], label: str = "", delays: Iterable[float] = DELAYS,
         sleep: Callable[[float], None] = time.sleep) -> T:
    """fn() with up to len(delays) retries on transient errors; the last error is raised."""
    delays = list(delays)
    for i in range(len(delays) + 1):
        try:
            return fn()
        except Exception as e:
            if i >= len(delays) or not is_transient(e):
                raise
            print(f"[RETRY] {label or 'call'}: {type(e).__name__} ({str(e)[:80]}); retry {i + 1}/{len(delays)} "
                  f"in {delays[i]:.0f}s")
            sleep(delays[i])
    raise RuntimeError("unreachable")


def skip_model(name: str) -> bool:
    return name in _FAILED_MODELS


def model_failed(name: str) -> None:
    _FAILED_MODELS.add(name)
    print(f"[RETRY] {name} kept failing; using the backup model for the rest of this run")
