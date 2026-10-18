"""
Assigns ipob-hubs taxonomy terms (IPO / stock / index hubs) to WordPress posts.

ensure_term(): finds an existing term through the plugin's /wp-json/ipob/v1/lookup (ISIN first, then NSE
symbol, then slug incl. old slugs) and creates it via /wp/v2/<rest_base> only when none exists.
assign_terms(): merges the resolved terms into the post's existing ones. Every call is fail-safe: if the
plugin is not installed or WordPress refuses, it logs and returns without raising.
Posts where a company was seen but no term could be assigned are appended to data/entity_review.jsonl.
"""
from __future__ import annotations

import datetime as _dt
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
REVIEW_LOG = ROOT / "data" / "entity_review.jsonl"

KINDS = {  # resolved key -> (taxonomy, REST base)
    "ipo": ("ipob_ipo", "ipos"),
    "stock": ("ipob_stock", "stocks"),
    "index": ("ipob_index", "indices"),
}
META_KEYS = ("isin", "nse_symbol", "bse_code", "board", "status", "linked_stock_term")

_plugin_missing = False


def _wp():
    from config import WP_URL
    from publisher.wp_client import get_auth_header
    return WP_URL.rstrip("/"), get_auth_header


def http_json(method: str, url: str, body: Optional[Dict] = None, auth: bool = True) -> Dict:
    """JSON request; returns {"status": int, "data": parsed body}."""
    _, get_auth = _wp()
    headers = {"Accept": "application/json", **(get_auth() if auth else {})}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return {"status": r.status, "data": json.loads(r.read().decode("utf-8") or "null")}
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read().decode("utf-8") or "null")
        except Exception:
            payload = None
        return {"status": e.code, "data": payload}


def ensure_term(kind: str, spec: Dict, http: Callable = None, base: Optional[str] = None) -> Optional[int]:
    """Term id for `spec` ({name, slug, isin?, nse_symbol?, ...}), creating the term if needed."""
    global _plugin_missing
    if _plugin_missing:
        return None
    http = http or http_json
    base = base or _wp()[0]
    tax, rest = KINDS[kind]
    q = {"taxonomy": tax, "slug": spec["slug"], "name": spec.get("name", "")}
    for k_spec, k_q in (("isin", "isin"), ("nse_symbol", "symbol")):
        if spec.get(k_spec):
            q[k_q] = spec[k_spec]
    res = http("GET", f"{base}/wp-json/ipob/v1/lookup?{urllib.parse.urlencode(q)}", auth=False)
    if res["status"] == 404:
        _plugin_missing = True
        print("[HUBS] ipob-hubs plugin not active on the site; skipping hub terms")
        return None
    if res["status"] == 200 and (res["data"] or {}).get("found"):
        return int(res["data"]["id"])
    meta = {k: spec[k] for k in META_KEYS if spec.get(k)}
    res = http("POST", f"{base}/wp-json/wp/v2/{rest}", {"name": spec["name"], "slug": spec["slug"], "meta": meta})
    if res["status"] in (200, 201) and isinstance(res["data"], dict) and res["data"].get("id"):
        print(f"[HUBS] created {tax} term '{spec['name']}' (/{spec['slug']}/)")
        return int(res["data"]["id"])
    existing = ((res["data"] or {}).get("data") or {}).get("term_id") if isinstance(res["data"], dict) else None
    if existing:                                    # term_exists race
        return int(existing)
    err_data = res.get("data") or {}
    if isinstance(err_data, dict) and "term_exists" in str(err_data.get("code", "")):
        term_id = (err_data.get("data") or {}).get("term_id")
        if term_id:
            return int(term_id)
    print(f"[HUBS] could not create {tax} term '{spec['slug']}' (HTTP {res['status']})")
    return None



def wanted_terms(resolved: Dict, ensure: Callable[[str, Dict], Optional[int]]) -> Dict[str, List[int]]:
    """{rest_base: [term ids]} for a resolve_terms() result."""
    out: Dict[str, List[int]] = {}
    if resolved.get("stock"):
        tid = ensure("stock", resolved["stock"])
        if tid:
            out.setdefault("stocks", []).append(tid)
    if resolved.get("ipo"):
        tid = ensure("ipo", resolved["ipo"])
        if tid:
            out.setdefault("ipos", []).append(tid)
    for ix in resolved.get("indices", []):
        tid = ensure("index", ix)
        if tid:
            out.setdefault("indices", []).append(tid)
    return out


def assign_terms(post_id: int, resolved: Dict, http: Callable = None, base: Optional[str] = None) -> Dict[str, List[int]]:
    """Adds the resolved hub terms to a post (keeps any terms it already has). Returns what was assigned."""
    try:
        http = http or http_json
        base = base or _wp()[0]
        want = wanted_terms(resolved, lambda k, s: ensure_term(k, s, http, base))
        if not want:
            return {}
        cur = http("GET", f"{base}/wp-json/wp/v2/posts/{int(post_id)}?_fields=ipos,stocks,indices&context=edit")
        have = cur["data"] if cur["status"] == 200 and isinstance(cur["data"], dict) else {}
        body = {k: sorted(set(have.get(k) or []) | set(v)) for k, v in want.items()}
        res = http("POST", f"{base}/wp-json/wp/v2/posts/{int(post_id)}", body)
        if res["status"] != 200:
            print(f"[HUBS] could not tag post {post_id} (HTTP {res['status']})")
            return {}
        return want
    except Exception as e:
        print(f"[HUBS] hub tagging skipped for post {post_id}: {type(e).__name__}")
        return {}


def log_review(post_id: Optional[int], title: str, reason: str, path: Path = REVIEW_LOG) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
                                "post_id": post_id, "title": title, "reason": reason}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def tag_published_post(post_id: int, title: str, content_html: str = "", company: Optional[str] = None, category: Optional[str] = None) -> Dict:
    """Pipeline hook: resolve + assign; logs posts that need a human look."""
    from research.entity_terms import resolve_terms
    if category and any(g in str(category).lower() for g in ("ipo-guide", "guide", "education", "knowledge")):
        print(f"[HUBS] post {post_id} belongs to guide category '{category}'; suppressing IPO hub creation")
    resolved = resolve_terms(title, content_html, company, category=category)
    if resolved.get("review"):
        log_review(post_id, title, resolved["review"])
    assigned = assign_terms(post_id, resolved)
    if assigned:
        print(f"[HUBS] post {post_id} tagged: " + ", ".join(f"{k}={v}" for k, v in assigned.items()))
    return {"resolved": resolved, "assigned": assigned}
