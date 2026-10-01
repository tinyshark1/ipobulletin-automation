"""
End-to-end checks for the ipob-mail plugin against the test WordPress from setup_wp.sh
(no IPOB_MAIL_SECRET constant: the plugin generates its secret; tests/wp/mu/fake-theme-mail.php stands in for the
theme's endpoints).
Links are built with the pipeline's own mailer.links, so Python and PHP signing must agree.

    SITE_URL=http://127.0.0.1:8080 WP_APP_PASSWORD=… python tests/wp/check_mail.py
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SITE = os.environ.get("SITE_URL", "http://127.0.0.1:8080").rstrip("/")
# The pipeline's own WordPress settings, pointed at the test site (mailer.settings reads them at import).
os.environ.update({"WORDPRESS_URL": SITE, "WORDPRESS_USERNAME": "admin",
                   "WORDPRESS_APP_PASSWORD": os.environ.get("WP_APP_PASSWORD", "")})
os.environ.pop("MAIL_LINK_SECRET", None)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mailer import links, settings, subscribers  # noqa: E402

AUTH = "Basic " + base64.b64encode(f"admin:{os.environ.get('WP_APP_PASSWORD', '').replace(' ', '')}".encode()).decode()
READER_AUTH = "Basic " + base64.b64encode(f"reader:{os.environ.get('READER_APP_PASSWORD', '').replace(' ', '')}".encode()).decode()
FAILS = []


def req(url, data=None, auth=False, method=None, ctype=None):
    headers = {"Authorization": auth if isinstance(auth, str) else AUTH} if auth else {}
    if ctype:
        headers["Content-Type"] = ctype
    if isinstance(data, (dict, list)):
        data = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    r = urllib.request.Request(url if url.startswith("http") else SITE + url, data=data, headers=headers, method=method)
    try:
        resp = urllib.request.urlopen(r, timeout=30)
        return resp.status, resp.headers, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


# ---- generated link secret (1.2.0) -------------------------------------------------------------------------
s, _, _ = req("/wp-json/ipob/v1/mail-secret")
check(s == 401, "mail-secret refuses anonymous requests")
s, _, _ = req("/wp-json/ipob/v1/mail-secret", auth=READER_AUTH)
check(s == 403, "mail-secret refuses an application password without publish_posts")
s, h, txt = req("/wp-json/ipob/v1/mail-secret", auth=True)
SECRET = json.loads(txt).get("secret", "") if s == 200 else ""
check(s == 200 and len(SECRET) == 64 and all(c in "0123456789abcdef" for c in SECRET), "secret generated: 64 hex chars")
check("no-store" in (h.get("Cache-Control") or ""), "mail-secret response is no-store")
s2, _, txt2 = req("/wp-json/ipob/v1/mail-secret", auth=True)
check(json.loads(txt2).get("secret") == SECRET, "secret is stable across requests")
s, _, txt = req("/wp-json/ipob/v1/mail-status", auth=True)
st = json.loads(txt) if s == 200 else {}
check(st.get("secret_source") == "option" and st.get("secret_autoloaded") is False, "secret stored as a non-autoloaded option")
check(settings.link_secret() == SECRET, "pipeline fetches the same secret with its application password")

ONE, TWO = "reader.one@example.com", "reader.two@example.com"
unsub_one = links.unsubscribe_url(ONE, SECRET, SITE)
prefs_two = links.preferences_url(TWO, SECRET, SITE)

# ---- theme per-post alerts are stopped --------------------------------------------------------------------
s, _, txt = req("/wp-json/ipob/v1/notify-subscribers", data=b"{}", auth=True, method="POST")
check(s == 200 and json.loads(txt).get("sent") == 0, "theme notify-subscribers endpoint replaced (sent 0)")
s, _, txt = req("/wp-json/ipob-test/v1/mail-probe?" + urllib.parse.urlencode({"subject": "[IPO Bulletin Alert] Test"}))
check(s == 200 and json.loads(txt).get("sent") is False, "wp_mail with '[IPO Bulletin Alert]' subject is blocked")
s, _, txt = req("/wp-json/ipob-test/v1/mail-probe?" + urllib.parse.urlencode({"subject": "Welcome to IPO Bulletin"}))
check(s == 200 and json.loads(txt).get("sent") is True, "other wp_mail (e.g. welcome email) still goes out")

# ---- REST is admin-only ------------------------------------------------------------------------------------
s, _, _ = req("/wp-json/ipob/v1/mail-suppressions")
check(s in (401, 403), "mail-suppressions needs auth")
s, _, txt = req("/wp-json/ipob/v1/mail-status", auth=True)
st = json.loads(txt) if s == 200 else {}
check(st.get("secret_configured") is True and st.get("blocked_alerts", 0) >= 1, "mail-status reports secret + blocked count")

# ---- unsubscribe flow --------------------------------------------------------------------------------------
s, h, html = req(unsub_one)
check(s == 200 and "<form method=\"post\"" in html and "Unsubscribe" in html, "GET unsubscribe shows a confirm form (no change on GET)")
check("no-cache" in (h.get("Cache-Control") or "") and "noindex" in (h.get("X-Robots-Tag") or ""), "personal pages are no-cache + noindex")
check(ONE not in html and "r***" in html, "page masks the address")
s, _, txt = req("/wp-json/ipob/v1/mail-suppressions", auth=True)
check(s == 200 and json.loads(txt)["count"] == 0, "GET did not unsubscribe")

s, _, txt = req(unsub_one, data={"List-Unsubscribe": "One-Click"})
check(s == 200 and txt.strip() == "Unsubscribed", "RFC 8058 one-click POST unsubscribes")
s, _, txt = req("/wp-json/ipob/v1/mail-suppressions", auth=True)
data = json.loads(txt) if s == 200 else {}
check(data.get("hashes") == [links.email_hash(ONE)], "suppression list holds only the SHA-256 hash")
subs = subscribers.parse_subscribers(json.loads(req("/wp-json/ipob/v1/subscribers", auth=True)[2]))
active = subscribers.filter_active(subs, subscribers.parse_suppressions(data))
check(subs == [ONE, TWO] and active == [TWO], "pipeline filter drops the unsubscribed reader")

s, _, html = req(prefs_two)
check(s == 200 and "Morning Brief" in html and "Unsubscribe from all emails" in html, "preferences page renders")
s, _, html = req(prefs_two, data={"ipob_action": "unsubscribe"})
check(s == 200 and "You are unsubscribed" in html, "preferences: unsubscribe button works")
s, _, html = req(prefs_two, data={"ipob_action": "resubscribe"})
check(s == 200 and "Save preferences" in html, "preferences: subscribe again works")

# ---- preferences (1.1.0) -----------------------------------------------------------------------------------
check('value="brief" checked' in html and 'value="alerts">' in html and 'value="weekly">' in html,
      "defaults: Morning Brief on, alerts and Sunday roundup off")
check('<label for="ipob-pref-alerts">' in html, "checkboxes have labels")
s, _, html = req(prefs_two, data=[("ipob_action", "save"), ("pref[]", "alerts"), ("pref[]", "weekly")])
check(s == 200 and "Saved." in html and 'value="alerts" checked' in html and 'value="brief">' in html,
      "saving preferences keeps the choices")
s, _, txt = req("/wp-json/ipob/v1/mail-prefs", auth=True)
data = json.loads(txt) if s == 200 else {}
check(data.get("prefs", {}).get(links.email_hash(TWO)) == {"brief": False, "alerts": True, "weekly": True}
      and TWO not in txt, "mail-prefs returns hashed choices only")
defaults, prefs = subscribers.parse_prefs(data)
check(subscribers.wants(TWO, "alerts", defaults, prefs) and not subscribers.wants(TWO, "brief", defaults, prefs)
      and subscribers.wants("someone@example.com", "brief", defaults, prefs), "pipeline reads the preferences")
s, _, _ = req("/wp-json/ipob/v1/mail-prefs")
check(s in (401, 403), "mail-prefs needs auth")
s, _, html = req(prefs_two, data={"ipob_action": "save"})
check(s == 200 and "You are unsubscribed" in html, "saving with nothing ticked unsubscribes")
req(prefs_two, data={"ipob_action": "resubscribe"})

# ---- alert log ---------------------------------------------------------------------------------------------
s, _, txt = req("/wp-json/ipob/v1/mail-alert-log?date=2026-10-01", auth=True)
check(s == 200 and json.loads(txt)["events"] == [] and json.loads(txt)["limit"] == 3, "alert log starts empty")
h1 = links.email_hash(ONE)
body = json.dumps({"date": "2026-10-01", "events": ["2026-10-01:opens:delta-foods-ipo"], "hashes": [h1, "junk"]}).encode()
s, _, txt = req("/wp-json/ipob/v1/mail-alert-log", data=body, auth=True, method="POST", ctype="application/json")
req("/wp-json/ipob/v1/mail-alert-log", data=body, auth=True, method="POST", ctype="application/json")
s, _, txt = req("/wp-json/ipob/v1/mail-alert-log?date=2026-10-01", auth=True)
log = json.loads(txt) if s == 200 else {}
check(log.get("events") == ["2026-10-01:opens:delta-foods-ipo"] and log.get("counts") == {h1: 2},
      "alert log dedupes events and counts per reader (hashes only)")
s, _, txt = req("/wp-json/ipob/v1/mail-alert-log?date=2026-10-02", auth=True)
check(s == 200 and json.loads(txt)["events"] == [], "a new day starts a fresh log")
s, _, _ = req("/wp-json/ipob/v1/mail-alert-log", data=body, method="POST", ctype="application/json")
check(s in (401, 403), "alert log writes need auth")

bad = unsub_one.replace("t=", "t=0") [:-1]
s, _, html = req(bad)
check(s == 400 and "grievance@ipobulletin.com" in html, "tampered token is rejected")
forged = links.unsubscribe_url(TWO, "wrong-secret", SITE)
s, _, _ = req(forged, data={"List-Unsubscribe": "One-Click"})
check(s == 400, "token signed with another secret is rejected")

# ---- bounces (1.2.1) -------------------------------------------------------------------------------------------
from tools import process_bounces  # noqa: E402

HARD, SOFT = "bounced.hard@example.com", "bounced.soft@example.com"
now = int(__import__("time").time())


def bounce(addr, kind, n, days_ago=1):
    return {"hash": links.email_hash(addr), "type": kind, "at": now - days_ago * 86400, "id": f"{n:032x}"}


def bounce_req(body, auth=True):
    return req("/wp-json/ipob/v1/mail-bounces", data=json.dumps(body).encode(), auth=auth, method="POST", ctype="application/json")


s, _, _ = bounce_req({"bounces": [bounce(HARD, "hard", 1)]}, auth=False)
check(s == 401, "mail-bounces refuses anonymous writes")
s, _, _ = bounce_req({"bounces": [bounce(HARD, "hard", 1)]}, auth=READER_AUTH)
check(s == 403, "mail-bounces refuses an application password without edit_posts")
s, _, txt = bounce_req({"bounces": [bounce(HARD, "hard", 1), bounce(SOFT, "soft", 2)], "dry_run": True})
d = json.loads(txt) if s == 200 else {}
check(s == 200 and d.get("dry_run") is True and d.get("newly_inactive") == 1, "dry run reports the outcome")
check(json.loads(req("/wp-json/ipob/v1/mail-bounces", auth=True)[2]).get("processed") == 0, "dry run saves nothing")
res = process_bounces.wp_post("ipob/v1/mail-bounces", {"bounces": [bounce(HARD, "hard", 1), bounce(SOFT, "soft", 2, 40),
                                                                   bounce(SOFT, "soft", 3), bounce(SOFT, "soft", 4)]})
check(res.get("hard") == 1 and res.get("soft") == 3 and res.get("newly_inactive") == 1,
      "pipeline client: hard bounce inactive at once; soft only counted (one is older than 30 days)")
res = process_bounces.wp_post("ipob/v1/mail-bounces", {"bounces": [bounce(SOFT, "soft", 4), {"hash": "nope", "type": "hard", "id": "x"}]})
check(res.get("duplicates") == 1 and res.get("invalid") == 1 and res.get("newly_inactive") == 0,
      "re-sent report is ignored; malformed report rejected")
res = process_bounces.wp_post("ipob/v1/mail-bounces", {"bounces": [bounce(SOFT, "soft", 5, 2)]})
check(res.get("newly_inactive") == 1 and res.get("inactive_total") == 2, "third soft bounce within 30 days: inactive")
s, _, txt = req("/wp-json/ipob/v1/mail-suppressions", auth=True)
data = json.loads(txt)
check({links.email_hash(HARD), links.email_hash(SOFT)} <= set(data["hashes"]) and data.get("bounced") == 2,
      "bounced hashes are in mail-suppressions (Morning Brief, alerts and roundup skip them)")
check(subscribers.filter_active([HARD, SOFT, "fine@example.com"], subscribers.parse_suppressions(data)) == ["fine@example.com"],
      "pipeline filter drops bounced readers")
st = json.loads(req("/wp-json/ipob/v1/mail-status", auth=True)[2])
check(st.get("version") == "1.2.1" and st.get("bounced") == 2, "mail-status reports version 1.2.1 and bounced count")
resub = links.preferences_url(HARD, SECRET, SITE)
s, _, html = req(resub, data={"ipob_action": "resubscribe"})
s, _, txt = req("/wp-json/ipob/v1/mail-suppressions", auth=True)
check(links.email_hash(HARD) not in json.loads(txt)["hashes"], "subscribing again from the preferences page clears the bounce")
check(HARD not in txt and SOFT not in txt, "no addresses in REST output")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
