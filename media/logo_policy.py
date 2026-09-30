"""
Logo use policy for IPO Bulletin images.

Rules (enforced here, used by every image path that shows a company logo):
* Only official, unmodified logos: from the company's press kit / media page, or a
  Wikimedia Commons file whose licence is known. Never AI-generated or AI-altered.
  Logos are only ever scaled (aspect ratio kept); never recoloured, cropped or redrawn.
* Identification size only, never the dominant element (see identification_size()).
* Every logo used is recorded with its source URL and licence in data/logo_sources.json.
  A company whose logo licence is unknown gets no logo.
* data/logo_blocklist.json is a takedown list: a blocked company (or source URL) never
  gets a logo, whatever logo_sources.json says.

data/logo_sources.json
    {"companies": {"<key>": {"name", "source_type": "press_kit"|"wikimedia_commons",
                             "source_url" (page that states the licence), "file_url",
                             "license", "recorded"}}}
data/logo_blocklist.json
    {"blocked": [{"company": "...", "source_url": "... (optional)", "reason": "...", "date": "YYYY-MM-DD"}]}
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import urllib.request
from pathlib import Path
from typing import Dict, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SOURCES_FILE = DATA_DIR / "logo_sources.json"
BLOCKLIST_FILE = DATA_DIR / "logo_blocklist.json"

USER_AGENT = "IPOBulletinBot/1.0 (https://ipobulletin.com; editorial logo lookup)"
FETCH_TIMEOUT = 10
SOURCE_TYPES = ("press_kit", "wikimedia_commons")

# Identification size: a logo never takes more than this share of the canvas.
LOGO_MAX_W_FRAC = 0.14
LOGO_MAX_H_FRAC = 0.12
LOGO_MAX_AREA_FRAC = 0.012

_UNKNOWN_LICENSES = {"", "unknown", "none", "n/a", "?", "all rights reserved", "non-free", "fair use"}


def company_key(name: str) -> str:
    n = re.sub(r"\b(ltd|limited|pvt|private|inc|corp|corporation|plc|ipo|shares?|stock)\b", " ", (name or "").lower())
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")


def license_is_known(license_name: Optional[str]) -> bool:
    return (license_name or "").strip().lower() not in _UNKNOWN_LICENSES


def _read_json(path: Path, default: Dict) -> Dict:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[LOGO] could not read {path.name}: {e}")
    return default


def load_sources() -> Dict:
    data = _read_json(SOURCES_FILE, {"companies": {}})
    data.setdefault("companies", {})
    return data


def load_blocklist() -> Dict:
    data = _read_json(BLOCKLIST_FILE, {"blocked": []})
    data.setdefault("blocked", [])
    return data


def is_blocked(company_name: str, source_url: str = "") -> bool:
    key = company_key(company_name)
    for b in load_blocklist().get("blocked", []):
        if key and company_key(b.get("company", "")) == key:
            return True
        if source_url and b.get("source_url") and b["source_url"] == source_url:
            return True
    return False


def get_recorded_logo(company_name: str) -> Optional[Dict]:
    """The recorded entry for a company, only when it is usable (official source, known licence, not blocked)."""
    key = company_key(company_name)
    if not key:
        return None
    entry = load_sources()["companies"].get(key)
    if not entry or not entry.get("file_url"):
        return None
    if entry.get("source_type") not in SOURCE_TYPES or not license_is_known(entry.get("license")):
        return None
    if is_blocked(company_name, entry.get("source_url", "")) or is_blocked(company_name, entry.get("file_url", "")):
        return None
    return entry


def record_logo_source(company_name: str, source_type: str, source_url: str, file_url: str, license_name: str) -> bool:
    """Record where a logo came from. Refuses (returns False) when the licence is unknown."""
    if source_type not in SOURCE_TYPES or not license_is_known(license_name):
        return False
    key = company_key(company_name)
    if not key:
        return False
    data = load_sources()
    data["companies"][key] = {
        "name": company_name, "source_type": source_type, "source_url": source_url,
        "file_url": file_url, "license": license_name.strip(),
        "recorded": _dt.date.today().isoformat(),
    }
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        SOURCES_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"[LOGO] could not save {SOURCES_FILE.name}: {e}")
    return True


def download(url: str) -> Optional[bytes]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            return resp.read()
    except Exception as e:
        print(f"[LOGO] download failed ({url}): {e}")
        return None


def recorded_logo_bytes(company_name: str) -> Optional[Tuple[bytes, Dict]]:
    """Bytes of the recorded official logo, or None. Never searches; only uses data/logo_sources.json."""
    entry = get_recorded_logo(company_name)
    if not entry:
        return None
    raw = download(entry["file_url"])
    return (raw, entry) if raw else None


def identification_size(logo_w: int, logo_h: int, canvas_w: int, canvas_h: int,
                        max_w_frac: float = LOGO_MAX_W_FRAC, max_h_frac: float = LOGO_MAX_H_FRAC) -> Tuple[int, int]:
    """Scaled (w, h) for a logo at identification size. Keeps the aspect ratio and never upscales."""
    if logo_w <= 0 or logo_h <= 0:
        return 0, 0
    ratio = min(1.0, (canvas_w * max_w_frac) / logo_w, (canvas_h * max_h_frac) / logo_h)
    area_cap = (canvas_w * canvas_h * LOGO_MAX_AREA_FRAC) / float(logo_w * logo_h)
    ratio = min(ratio, area_cap ** 0.5)
    return max(1, int(logo_w * ratio)), max(1, int(logo_h * ratio))


def scale_logo(logo_img, canvas_w: int, canvas_h: int, **kw):
    """Uniform scale only (no crop, recolour or filter), so the logo stays unmodified."""
    from PIL import Image
    w, h = identification_size(logo_img.width, logo_img.height, canvas_w, canvas_h, **kw)
    if (w, h) == logo_img.size:
        return logo_img
    return logo_img.resize((w, h), Image.LANCZOS)
