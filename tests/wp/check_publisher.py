"""
End-to-end checks for ipob-publisher 1.4.0 (publishing guarantee, layer L2) against the test WordPress from
setup_wp.sh. tests/wp/mu/fake-publisher-http.php stands in for Gemini and GitHub and captures mail.
The pipeline's own client (content/slot_control.py) is used for the lock and outcome calls, so Python and PHP agree.

    SITE_URL=http://127.0.0.1:8080 WP_APP_PASSWORD=… READER_APP_PASSWORD=… python tests/wp/check_publisher.py
"""
import base64
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

SITE = os.environ.get("SITE_URL", "http://127.0.0.1:8080").rstrip("/")
os.environ.update({"WORDPRESS_URL": SITE, "WORDPRESS_USERNAME": "admin",
                   "WORDPRESS_APP_PASSWORD": os.environ.get("WP_APP_PASSWORD", "")})
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from content import slot_control as SC  # noqa: E402

AUTH = "Basic " + base64.b64encode(f"admin:{os.environ.get('WP_APP_PASSWORD', '').replace(' ', '')}".encode()).decode()
READER = "Basic " + base64.b64encode(f"reader:{os.environ.get('READER_APP_PASSWORD', '').replace(' ', '')}".encode()).decode()
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
FAILS = []


def call(path, body=None, method=None, auth=AUTH):
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth
    r = urllib.request.Request(SITE + "/wp-json/" + path, data=json.dumps(body).encode() if body is not None else None,
                               headers=headers, method=method or ("POST" if body is not None else "GET"))
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode() or "null")
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        try:
            return e.code, json.loads(txt)
        except ValueError:
            return e.code, txt


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def setopt(key, value):
    call("ipob-test/v1/set", {"key": key, "value": value})


def _log_cache():
    s, data = call("ipob-test/v1/log")
    return data if isinstance(data, list) else []


# ---- permissions ------------------------------------------------------------------------------------------------
s, _ = call("ipob-publisher/v1/slot-lock", {"slot": "2030-01-01T08", "layer": "L1"}, auth=None)
check(s == 401, "slot-lock refuses anonymous requests")
s, _ = call("ipob-publisher/v1/outcome", {"slot": "2030-01-01T08", "layer": "L1", "outcome": "held"}, auth=READER)
check(s == 403, "outcome refuses an application password without manage_options")

# ---- slot lock: one layer per slot -------------------------------------------------------------------------------
ok, why = SC.acquire("2030-01-01T08", "L1")
check(ok and "locked by L1" in why, f"L1 gets a free slot ({why})")
ok, why = SC.acquire("2030-01-01T08", "L2")
check(not ok and "held by L1" in why, f"L2 is refused while L1 holds the slot ({why})")
ok, _ = SC.acquire("2030-01-01T08", "L1")
check(ok, "the holder can renew its own lock")
s, d = call("ipob-publisher/v1/slot-lock", {"slot": "08 Oct", "layer": "L9"})
check(s == 409 and "invalid" in d.get("reason", ""), "invalid slot / layer refused")
s, post = call("wp/v2/posts", {"title": "Slot filled test post", "status": "publish", "content": "x",
                               "date_gmt": "2026-01-02T03:10:00"})                 # 08:40 IST
ok, why = SC.acquire("2026-01-02T08", "L3")
check(not ok and "already has post" in why, f"a slot that already has a post is refused ({why})")

# ---- outcomes ------------------------------------------------------------------------------------------------------
check(SC.report("api_error", "gemini-2.5-flash 503", slot="2030-01-01T08", who="L1"), "L1 outcome accepted")
SC.report("redispatched", "model=backup", slot="2030-01-01T08", who="L2")
s, d = call("ipob-publisher/v1/outcome?slot=2030-01-01T08")
o = (d or {}).get("2030-01-01T08", {})
check(o.get("L1", {}).get("outcome") == "api_error" and o.get("L2", {}).get("outcome") == "redispatched",
      "per-layer outcomes are read back for the slot")

# ---- evergreen generator: dry run, then publish -----------------------------------------------------------------------
setopt("ipob_publisher_gemini_key", "")
s, d = call("ipob-publisher/v1/generate-evergreen", {"dry_run": "1"})
check(s == 200 and not d["ok"] and "No Gemini API key" in d["reason"], "no key: the generator says so")
setopt("ipob_publisher_gemini_key", "test-key")
s, d = call("ipob-publisher/v1/generate-evergreen", {"dry_run": "1"})
check(s == 200 and d.get("ok") and d.get("dry_run") and d.get("words", 0) >= 400 and d.get("id") == 0,
      f"dry run writes and checks an article without publishing ({d.get('title')}, {d.get('words')} words)")
bank = json.loads((Path(__file__).resolve().parents[2] / "wp-plugin/ipob-publisher/data/evergreen-bank.json").read_text())
check(d.get("title") in [t["title"] for t in bank["topics"]], "the headline comes from the synced bank")
setopt("ipob_test_gemini_status", "503")
s, d = call("ipob-publisher/v1/generate-evergreen", {"dry_run": "1"})
check(not d.get("ok") and "HTTP 503" in d.get("reason", ""), "Gemini 503 after retries is reported, nothing published")
setopt("ipob_test_gemini_status", None)

# ---- observer flow for one slot (IST hour 10 today) -------------------------------------------------------------------
setopt("ipob_publisher_gh_token", "test-token")
today = (dt.datetime.now(IST).date() - dt.timedelta(days=1)).isoformat()   # never the live slot: posts made now land in today
slot = f"{today}T10"
SC.report("api_error", "gemini-2.5-flash 503 UNAVAILABLE", slot=slot, who="L1")
s, d = call("ipob-test/v1/observe", {"at": f"{today} 10:20:00"})
check(d.get("action") == "none", "before :25 the observer waits")
s, d = call("ipob-test/v1/observe", {"at": f"{today} 10:27:00"})
gh = [r for r in _log_cache() if r.get("to") == "github"]
check(d.get("action") == "dispatch_backup" and gh and gh[-1]["inputs"].get("model") == "backup"
      and gh[-1]["inputs"].get("source") == "wp-observer" and gh[-1]["inputs"].get("force") == "false",
      f"at :27 after an L1 model error: re-dispatch with model=backup ({gh[-1]['inputs'] if gh else None})")
s, d = call("ipob-test/v1/observe", {"at": f"{today} 10:32:00"})
check(d.get("action") == "none", "no second dispatch for the same slot")
s, d = call("ipob-test/v1/observe", {"at": f"{today} 10:42:00"})
check(d.get("action") == "self_publish" and "published evergreen guide" in d.get("detail", ""),
      f"at :42 with the slot still empty: publishes an evergreen guide ({d.get('detail')})")
pid = int(d.get("detail", "#0").rsplit("#", 1)[-1] or 0)
s, p = call(f"wp/v2/posts/{pid}?context=edit")
cats = [c["name"] for c in call("wp/v2/categories?per_page=50")[1]]
check(s == 200 and p["status"] == "publish" and "IPO Guides" in cats and "SEBI" in p["content"]["raw"],
      "the guide is live in IPO Guides with the disclaimer")
s, d = call("ipob-publisher/v1/outcome?slot=" + slot)
check(d[slot]["L2"]["outcome"] == "published" and d[slot]["L2"]["posts"] == [pid], "L2 reports published + post ID")

# GitHub down: dispatch fails -> publish at once (new slot, hour 11)
setopt("ipob_test_github_status", "503")
s, d = call("ipob-test/v1/observe", {"at": f"{today} 11:26:00"})
check(d.get("action") == "self_publish", f"dispatch failed: the observer publishes without waiting for :40 ({d.get('detail')})")
setopt("ipob_test_github_status", None)

# an older publish.yml without the 1.4.0 inputs: 422 -> resent with topic / force only
setopt("ipob_test_old_workflow", "1")
before = len([r for r in _log_cache() if r.get("to") == "github"])
s, d = call("ipob-test/v1/observe", {"at": f"{today} 12:26:00"})
gh = [r for r in _log_cache() if r.get("to") == "github"][before:]
check(len(gh) == 2 and set(gh[1]["inputs"]) == {"force", "topic"} and d.get("action") == "dispatch_recovery",
      "422 from an older workflow: the dispatch is resent with the original inputs")
setopt("ipob_test_old_workflow", None)

# every layer missed hour 13: one email per gap (earlier observer calls above already alerted their own gaps)
setopt("ipob_publisher_gap_alerted", None)
SC.report("no_candidate", "all stale", slot=f"{today}T13", who="L1")
mails = lambda: [r for r in _log_cache() if r.get("to") == "mail"]       # noqa: E731
n0 = len(mails())
call("ipob-test/v1/observe", {"at": f"{today} 14:06:00"})
call("ipob-test/v1/observe", {"at": f"{today} 14:11:00"})
m = mails()[n0:]
check(len(m) == 1 and "L1: no_candidate" in m[0]["message"] and "L3: no report" in m[0]["message"],
      "a slot missed by every layer emails the owner once, with each layer's outcome")

# observer off
setopt("ipob_publisher_observer_enabled", "0")
s, d = call("ipob-test/v1/observe", {"at": f"{today} 15:30:00"})
check(d.get("action") == "none" and "disabled" in d.get("detail", ""), "the observer can be switched off")
setopt("ipob_publisher_observer_enabled", None)

print(f"\n{len(FAILS)} failure(s)" if FAILS else "\nall publisher checks passed")
sys.exit(1 if FAILS else 0)
