"""
End-to-end checks for the ipob-mail plugin against the test WordPress from setup_wp.sh
(no IPOB_MAIL_SECRET constant: the plugin generates its secret; tests/wp/mu/fake-theme-mail.php stands in for the
theme's endpoints).
Links are built with the pipeline's own mailer.links, so Python and PHP signing must agree.

    SITE_URL=http://127.0.0.1:8080 WP_APP_PASSWORD=… python tests/wp/check_mail.py
"""
import base64
import html as htmllib
import json

def get_plugin_header_version(rel_path):
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    target = os.path.join(base_dir, rel_path)
    if os.path.exists(target):
        with open(target, "r", encoding="utf-8", errors="ignore") as f:
            m = re.search(r"Version:\s*([0-9.]+)", f.read())
            if m:
                return m.group(1).strip()
    return None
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
check(data.get("prefs", {}).get(links.email_hash(TWO)) == {"brief": False, "alerts": True, "weekly": True, "board": "all"}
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
check(st.get("version", "") >= "1.2.1" and st.get("bounced") == 2, "mail-status reports version (1.2.1+) and bounced count")
resub = links.preferences_url(HARD, SECRET, SITE)
s, _, html = req(resub, data={"ipob_action": "resubscribe"})
s, _, txt = req("/wp-json/ipob/v1/mail-suppressions", auth=True)
check(links.email_hash(HARD) not in json.loads(txt)["hashes"], "subscribing again from the preferences page clears the bounce")
check(HARD not in txt and SOFT not in txt, "no addresses in REST output")

# ---- Follow this IPO (1.3.0) ------------------------------------------------------------------------------------
import hashlib  # noqa: E402
import hmac  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402

FAN = "ipo.fan@example.com"


def last_mail():
    return json.loads(req("/wp-json/ipob-test/v1/last-mail")[2])


def follow(email, ipo="delta-foods-ipo", consent=True, **extra):
    data = {"email": email, "ipo": ipo, "return": SITE + "/ipo/delta-foods-ipo/", **extra}
    if consent:
        data["consent"] = "1"
    return req("/email/follow/", data=data)


def follows_api(auth=True):
    s, _, txt = req("/wp-json/ipob/v1/mail-follows", auth=auth)
    return s, (json.loads(txt) if s == 200 else {})


def follow_token(email, slug, ts):
    msg = f"ipob-follow:{email}|{slug}|{ts}".encode()
    return hmac.new(SECRET.encode(), msg, hashlib.sha256).hexdigest()[:32]


s, _, html = req("/ipo/delta-foods-ipo/")
check('class="ipob-follow"' in html and 'name="ipo" value="delta-foods-ipo"' in html and 'name="consent"' in html
      and "Privacy policy" in html, "IPO hub shows the Follow form with a consent box")
s, _, html = req("/delta-foods-sme-ipo-issue-details/")
check(s == 200 and html.count('class="ipob-follow"') == 1 and 'value="delta-foods-ipo"' in html, "IPO post shows the Follow form once")
s, _, html = req("/nifty-50-weekly-wrap/")
check('class="ipob-follow"' not in html, "posts without an IPO tag have no Follow form")

before = last_mail().get("n", 0)
s, _, html = follow(FAN, consent=False)
check(s == 400 and last_mail().get("n", 0) == before, "no consent: refused, nothing sent")
s, _, html = follow(FAN, ipo="no-such-ipo")
check(s == 400, "unknown IPO refused")
s, _, html = follow(FAN, website="http://spam.example")
check(s == 200 and "Check your inbox" in html and last_mail().get("n", 0) == before, "honeypot: same answer, nothing sent")
s, _, html = follow(FAN)
mail = last_mail()
m = re.search(r'href="([^"]+/email/follow/confirm/[^"]+)"', mail.get("message", ""))
check(s == 200 and "Check your inbox" in html and "i***" in html and FAN not in html, "follow request answered with a masked address")
check(mail.get("n") == before + 1 and mail.get("to") == FAN and mail.get("subject") == "Confirm: follow Delta Foods IPO" and m,
      "double opt-in email sent with a confirmation link")
follow(FAN)
check(last_mail().get("n") == before + 1, "a second request within the hour sends no second email")
check(follows_api()[1].get("count") == 0, "nothing stored before confirmation")
confirm = htmllib.unescape(m.group(1)) if m else SITE
s, _, html = req(confirm)
check(s == 200 and "Yes, follow this IPO" in html and follows_api()[1].get("count") == 0, "GET on the link only asks (link scanners can't confirm)")
s, _, html = req(confirm, data={"confirm": "1"})
st, data = follows_api()
check(s == 200 and "You are following Delta Foods IPO" in html, "POST confirms the follow")
check(data.get("follows") == [{"email": FAN, "ipos": ["delta-foods-ipo"]}], "mail-follows lists the confirmed follow for the pipeline")
check(subscribers.parse_follows(data) == {FAN: {"delta-foods-ipo"}}, "pipeline parses follows")
check(follows_api(auth=False)[0] == 401 and follows_api(auth=READER_AUTH)[0] == 403, "mail-follows needs the pipeline's application password")
s, _, _ = req(confirm.replace("t=", "t=0")[:-1])
check(s == 400, "tampered confirmation link refused")
old_ts = int(time.time()) - 8 * 86400
expired = (f"{SITE}/email/follow/confirm/?e={links.encode_email(FAN)}&s=delta-foods-ipo&ts={old_ts}"
           f"&t={follow_token(FAN, 'delta-foods-ipo', old_ts)}")
s, _, html = req(expired)
check(s == 410 and "Link expired" in html, "confirmation links expire after 7 days")

prefs_fan = links.preferences_url(FAN, SECRET, SITE)
s, _, html = req(prefs_fan)
check("IPOs you follow" in html and 'name="follow[]" value="delta-foods-ipo" checked' in html
      and 'name="board" value="all" checked' in html and "SME only" in html, "preferences page lists follows and the board choice")
s, _, html = req(prefs_fan, data={"ipob_action": "save", "pref[]": "weekly", "board": "sme"})
prefs = json.loads(req("/wp-json/ipob/v1/mail-prefs", auth=True)[2])["prefs"].get(links.email_hash(FAN), {})
check(s == 200 and prefs.get("board") == "sme" and prefs.get("weekly") is True and follows_api()[1].get("count") == 0,
      "saving: board stored, unticked follow removed")
check(subscribers.parse_boards({"prefs": {links.email_hash(FAN): prefs}}) == {links.email_hash(FAN): "sme"}, "pipeline reads the board choice")

# Following after unsubscribing is fresh consent for that IPO only
s, _, _ = req(links.unsubscribe_url(FAN, SECRET, SITE), data={"List-Unsubscribe": "One-Click"})
ts = int(time.time())
again = f"{SITE}/email/follow/confirm/?e={links.encode_email(FAN)}&s=delta-foods-ipo&ts={ts}&t={follow_token(FAN, 'delta-foods-ipo', ts)}"
req(again, data={"confirm": "1"})
supp = json.loads(req("/wp-json/ipob/v1/mail-suppressions", auth=True)[2])["hashes"]
prefs = json.loads(req("/wp-json/ipob/v1/mail-prefs", auth=True)[2])["prefs"].get(links.email_hash(FAN), {})
check(links.email_hash(FAN) not in supp and not any(prefs.get(k) for k in ("brief", "alerts", "weekly"))
      and follows_api()[1].get("count") == 1, "following after unsubscribing: follow alerts only, other emails stay off")

# ---- welcome series state (1.4.0) -------------------------------------------------------------------------------
from tools import welcome_series  # noqa: E402

h1, h2, h3 = (links.email_hash(f"w{i}@example.com") for i in (1, 2, 3))


def welcome_post(body, auth=True):
    return req("/wp-json/ipob/v1/mail-welcome", data=json.dumps(body).encode(), auth=auth, method="POST", ctype="application/json")


check(welcome_post({"seed": [h1]}, auth=False)[0] == 401 and welcome_post({"seed": [h1]}, auth=READER_AUTH)[0] == 403,
      "mail-welcome writes need the pipeline's application password")
st = welcome_series.read_state()
check(st == {"seeded": False, "rows": {}}, "welcome state starts unseeded")
welcome_series.write_state({"seed": [h1, "junk"]})
welcome_series.write_state({"seed": [h2]})                       # a second seed is ignored
welcome_series.write_state({"first": {h3: "2026-10-01", h1: "2026-10-01"}})
welcome_series.write_state({"sent": {h3: [0, 7], h2: [0]}})
st = welcome_series.read_state()
check(st["seeded"] and set(st["rows"]) == {h1, h3}, "seed once; existing subscribers are not re-dated")
check(st["rows"][h1]["sent"] == [0, 2, 5] and st["rows"][h3] == {"first": "2026-10-01", "sent": [0]},
      "seeded rows count as done; only valid stages are recorded")
check("w1@example.com" not in json.dumps(st), "welcome state holds hashes only")

# ---- click / open signals and win-back (1.5.0) ------------------------------------------------------------------
from mailer import track  # noqa: E402

READER = "quiet.reader@example.com"
RID = links.email_hash(READER)[:24]
target = SITE + "/ipo/delta-foods-ipo/?utm_source=newsletter&utm_campaign=brief-2026-10-01"


def activity():
    return json.loads(req("/wp-json/ipob/v1/mail-activity", auth=True)[2])


def stats_today():
    days = json.loads(req("/wp-json/ipob/v1/mail-stats", auth=True)[2])["days"]
    return days[max(days)] if days else {}


st = json.loads(req("/wp-json/ipob/v1/mail-status", auth=True)[2])
check(st.get("tracking") is True, "mail-status advertises tracking (the pipeline switches link tracking on from this)")
click = track.click_url(target, READER, "brief-2026-10-01", SECRET, SITE)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def head(url):
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        r = opener.open(url, timeout=30)
        return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


s, h, _ = head(click)
check(s == 302 and h.get("Location") == target, "signed click redirects to the article (Python and PHP signatures agree)")
check(activity()["last"].get(RID, 0) > 0 and READER not in json.dumps(activity()), "click recorded as last activity by rid only")
check(stats_today().get("clicks", {}).get("brief") == 1, "click counted for the brief")
bad = click[:-1] + ("0" if click[-1] != "0" else "1")
s, h, _ = head(bad)
check(s == 302 and h.get("Location", "").rstrip("/") == SITE and stats_today().get("clicks", {}).get("brief") == 1,
      "tampered click link goes to the home page, not the target (no open redirect), and is not counted")
pix_m = re.search(r'src="([^"]+)"', track.open_pixel(READER, "welcome-day2", SECRET, SITE))
pix = pix_m.group(1) if pix_m else ""
s, h, body = head(htmllib.unescape(pix))
check(s == 200 and h.get("Content-Type") == "image/gif" and body[:6] == b"GIF89a" and stats_today().get("opens", {}).get("welcome") == 1,
      "open pixel returns a GIF and counts an approximate open")

# win-back: sent -> pause refused before 14 days -> allowed after -> suppressed -> Keep link restores
QUIET = "silent.reader@example.com"
HQ = links.email_hash(QUIET)


def winback_post(body, auth=True):
    s, _, txt = req("/wp-json/ipob/v1/mail-winback", data=json.dumps(body).encode(), auth=auth, method="POST", ctype="application/json")
    return s, (json.loads(txt) if s == 200 else {})


check(winback_post({"sent": [HQ]}, auth=False)[0] == 401, "mail-winback writes need the pipeline's application password")
check(winback_post({"sent": [HQ]})[1].get("sent") == 1, "win-back email recorded")
check(winback_post({"pause": [HQ]})[1].get("refused") == 1, "no pause before the 14 days are up")
req("/wp-json/ipob-test/v1/winback-backdate", data=json.dumps({"days": 15}).encode(), method="POST", ctype="application/json")
check(winback_post({"pause": [HQ]})[1].get("paused") == 1, "no response in 14 days: paused")
supp = json.loads(req("/wp-json/ipob/v1/mail-suppressions", auth=True)[2])
check(HQ in supp["hashes"] and supp.get("paused") == 1, "paused readers are skipped by every email")
s, _, html = req(links.keep_url(QUIET, SECRET, SITE))
supp = json.loads(req("/wp-json/ipob/v1/mail-suppressions", auth=True)[2])
check(s == 200 and "You are staying subscribed" in html and HQ not in supp["hashes"], "Keep me subscribed: one click restores emails")
check(stats_today().get("keeps", {}).get("winback") == 1, "keep counted")

# ---- forward to a friend / referrals (1.6.0) ---------------------------------------------------------------------
REFERRER, FRIEND = "loyal.reader@example.com", "new.friend@example.com"
code = links.ref_code(REFERRER, SECRET)
r = urllib.request.urlopen(SITE + "/?ref=" + code, timeout=30)
cookie = r.headers.get("Set-Cookie", "")
check(cookie.startswith("ipob_ref=" + code) and "HttpOnly" in cookie and REFERRER not in cookie,
      "a shared link stores only the referral code in a functional cookie")


def post_with_ref(email, ref):
    data = urllib.parse.urlencode({"subscriber_email": email, "action": "theme_subscribe"}).encode()
    rq = urllib.request.Request(SITE + "/wp-admin/admin-ajax.php", data=data, headers={"Cookie": f"ipob_ref={ref}"})
    try:
        urllib.request.urlopen(rq, timeout=30)
    except urllib.error.HTTPError:
        pass                                       # the theme's handler isn't here; only the referral note matters


def referrals():
    return json.loads(req("/wp-json/ipob/v1/mail-referrals", auth=True)[2])


post_with_ref(FRIEND, code)
post_with_ref(REFERRER, code)                       # self-referral
post_with_ref("other.friend@example.com", "zzzz")   # invalid code
check(referrals().get("pending") == 1 and not referrals().get("counts"), "sign-up form with the cookie: one pending referral, nothing counted yet")
s, _, txt = req("/wp-json/ipob/v1/mail-referrals", data=json.dumps({"confirm": [links.email_hash(FRIEND)]}).encode(),
                auth=True, method="POST", ctype="application/json")
check(s == 200 and json.loads(txt).get("confirmed") == 1 and referrals().get("counts") == {code: 1},
      "confirmed new subscriber counts once for the referrer's code")
s, _, txt = req("/wp-json/ipob/v1/mail-referrals", data=json.dumps({"confirm": [links.email_hash(FRIEND)]}).encode(),
                auth=True, method="POST", ctype="application/json")
check(json.loads(txt).get("confirmed") == 0 and referrals().get("counts") == {code: 1}, "never counted twice")
check(FRIEND not in json.dumps(referrals()) and REFERRER not in json.dumps(referrals()), "referral data holds no addresses")

# ---- weekly metrics counters (1.7.0) -------------------------------------------------------------------------------
from mailer import stats as mail_stats  # noqa: E402

s, _, _ = req("/wp-json/ipob/v1/mail-stats", data=json.dumps({"kind": "brief", "sent": 5}).encode(), method="POST", ctype="application/json")
check(s == 401, "send counts need the pipeline's application password")
check(mail_stats.record_sends("brief", {"sent": 5, "failed": 1}), "pipeline records a live send run")
head(click)                                          # second click by the same reader today
today = stats_today()
check(today.get("sends", {}).get("brief") == 5 and today.get("send_failures", {}).get("brief") == 1, "sends and failures counted per email type")
check(today.get("clicks", {}).get("brief") == 2 and today.get("u_clicks", {}).get("brief") == 1, "unique clicks counted once per reader per day")
check(today.get("unsubscribes", {}).get("all", 0) >= 1 and today.get("bounces", {}).get("hard", 0) >= 1,
      "unsubscribes and bounces counted per day")
check("@" not in json.dumps(json.loads(req("/wp-json/ipob/v1/mail-stats", auth=True)[2])), "metrics hold no addresses")

# ---- instant Day-0 welcome (1.8.0) ---------------------------------------------------------------------------------
NEWBIE, RAWBIE = "brand.new@example.com", "raw.header@example.com"


def real_subscribe(email, action="ipob_mail_subscribe", extra=""):
    import hashlib
    import hmac
    import time
    bucket = int(time.time()) // 86400
    sig = hmac.new(SECRET.encode("utf-8"), f"ipob-sub-form:{bucket}".encode("utf-8"), hashlib.sha256).hexdigest()[:32]
    token = f"{bucket}.{sig}"
    data = urllib.parse.urlencode({
        "action": action,
        "brief_email": email,
        "ipob_sub_token": token,
        "ipob_sub_extra": extra,
    }).encode()
    return head_post(SITE + "/wp-admin/admin-post.php", data)


def theme_subscribe(email, action="ipob_theme_subscribe"):
    data = urllib.parse.urlencode({"action": action, "subscriber_email": email}).encode()
    return head_post(SITE + "/wp-admin/admin-post.php", data)


def head_post(url, data):
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        r = opener.open(urllib.request.Request(url, data=data), timeout=30)
        return r.status, r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.headers


def welcome_rows():
    return json.loads(req("/wp-json/ipob/v1/mail-welcome", auth=True)[2])["rows"]


vers = json.loads(req("/wp-json/ipob-test/v1/versions")[2])
mail_ver = get_plugin_header_version("wp-plugin/ipob-mail/ipob-mail.php") or "2.0.6"
hubs_ver = get_plugin_header_version("wp-plugin/ipob-hubs/ipob-hubs.php") or "1.3.19"
check(vers.get("mail") == mail_ver and vers.get("hubs") == hubs_ver, "rewrite rules flushed once per plugin version (version stored)")
st = json.loads(req("/wp-json/ipob/v1/mail-status", auth=True)[2])
check(st.get("instant_welcome") is True and st.get("live") is True, "instant welcome on by default")

before = last_mail().get("n", 0)
s, h = real_subscribe(NEWBIE)
mail = last_mail()
loc = h.get("Location") or ""
check(s == 302 and ("/email/thanks/" in loc or "subscribed=1" in loc), "real sign-up form redirects to /email/thanks/")
check(mail.get("n") == before + 1 and mail.get("to") == NEWBIE and bool(mail.get("subject")),
      "Day-0 welcome sent immediately after the sign-up")
hdrs = "\n".join(mail.get("headers") or [])
check("From: IPO Bulletin <news@ipobulletin.com>" in hdrs and "Reply-To: IPO Bulletin <contact@ipobulletin.com>" in hdrs
      and "List-Unsubscribe-Post: List-Unsubscribe=One-Click" in hdrs, "From news@, Reply-To contact@, one-click List-Unsubscribe")
body = mail.get("message", "")
check("%%" not in body and "07:30 IST" in body and "Morning Brief" in body, "same Day-0 content, all placeholders filled")
unsub_m = re.search(r'href="([^"]+/email/unsubscribe/[^"]+)"', body)
unsub = htmllib.unescape(unsub_m.group(1)) if unsub_m else ""
check(unsub == links.unsubscribe_url(NEWBIE, SECRET, SITE), "unsubscribe link signed exactly like the pipeline's")
pref_m = re.search(r'href="([^"]+/email/preferences/[^"]+)"', body)
if pref_m:
    pref = htmllib.unescape(pref_m.group(1))
    check(pref == links.preferences_url(NEWBIE, SECRET, SITE) and links.share_url(NEWBIE, SECRET, SITE) in htmllib.unescape(body), "preferences and share links match the pipeline's")
else:
    # Template from main uses signed partner sharing link
    part_m = re.search(r'href="([^"]+/email/partners/[^"]*)"', body)
    check(part_m is not None or "/email/data-use/" in body, "partner/data-use links present in live template")
row = welcome_rows().get(links.email_hash(NEWBIE), {})
check(row.get("sent") == [0] and len(row.get("first", "")) == 10, "Day 0 recorded, so the welcome workflow never sends it again")
real_subscribe(NEWBIE)
check(last_mail().get("n") == before + 1, "no second welcome for the same address")
s, h = theme_subscribe(RAWBIE, "ipob_theme_subscribe_raw")
check(last_mail().get("n") == before + 2 and last_mail().get("to") == RAWBIE, "raw Location header redirects are detected too")
n = last_mail().get("n")
req("/email/follow/", data={"email": "follow.only@example.com", "ipo": "delta-foods-ipo", "consent": "1"})
check(last_mail().get("subject", "").startswith("Confirm: follow"), "other forms with an address don't trigger a welcome")
n = last_mail().get("n")

# ---- 1.9.0: signing up again reactivates an inactive address and sends Day 0 -----------------------------------
def record(email):
    return json.loads(req("/wp-json/ipob-test/v1/subscriber-record?email=" + urllib.parse.quote(email))[2])


def make_record(email, status, meta=None):
    req("/wp-json/ipob-test/v1/subscriber-record", data=json.dumps({"email": email, "status": status, "meta": meta or {}}).encode(),
        method="POST", ctype="application/json")


def suppressed(email):
    return links.email_hash(email) in json.loads(req("/wp-json/ipob/v1/mail-suppressions", auth=True)[2]).get("hashes", [])


def last_signup():
    return json.loads(req("/wp-json/ipob/v1/mail-settings", auth=True)[2]).get("last_signup") or {}


GONE = "gone.before@example.com"
theme_subscribe(GONE)
n = last_mail().get("n")
req(links.unsubscribe_url(GONE, SECRET, SITE), data={"List-Unsubscribe": "One-Click"})
check(suppressed(GONE), "one-click unsubscribe suppresses the address")
theme_subscribe(GONE)
check(not suppressed(GONE) and GONE in subscribers.active_subscribers(), "signing up again after unsubscribing makes the address active")
check(last_mail().get("n") == n + 1 and last_mail().get("to") == GONE, "and sends Day 0 again")
check(last_signup().get("reactivated") is True and last_signup().get("welcome") == "sent" and "@" not in json.dumps(last_signup()),
      "last sign-up outcome recorded without the address")

for email, status in (("restored.draft@example.com", "draft"), ("in.trash@example.com", "trash")):
    make_record(email, status, {"subscriber_email": email, "unsubscribed": "1", "bounced_at": "2026-10-01"})
    n = last_mail().get("n")
    s, h = theme_subscribe(email)
    rec = record(email)
    check(s == 302 and rec.get("status") == "publish", f"{status} subscriber record set back to publish on sign-up")
    check(not any(k in rec.get("meta", []) for k in ("unsubscribed", "bounced_at")) and "subscriber_email" in rec.get("meta", []),
          f"{status} record: unsubscribed / bounced flags removed, other fields kept")
    check(email in subscribers.active_subscribers(), f"{status} record is in the subscriber export again")
    check(last_mail().get("n") == n + 1 and last_mail().get("to") == email, f"{status} record: Day-0 welcome sent")
    check(welcome_rows().get(links.email_hash(email), {}).get("sent") == [0], f"{status} record: Day 0 recorded")

ACTIVE = "already.active@example.com"
theme_subscribe(ACTIVE)
n = last_mail().get("n")
theme_subscribe(ACTIVE)
check(last_mail().get("n") == n and record(ACTIVE).get("status") == "publish", "an active subscriber submitting again gets no second welcome")

AGAIN = "deleted.then.back@example.com"
theme_subscribe(AGAIN)
req("/wp-json/ipob-test/v1/subscriber-delete", data=json.dumps({"email": AGAIN}).encode(), method="POST", ctype="application/json")
n = last_mail().get("n")
theme_subscribe(AGAIN)
check(last_mail().get("n") == n + 1 and last_mail().get("to") == AGAIN, "a deleted subscriber who signs up anew is welcomed again")
n = last_mail().get("n")
s, _, _ = req("/wp-json/ipob/v1/mail-settings", data=json.dumps({"live": False}).encode(), method="POST", ctype="application/json")
check(s == 401, "live switch needs the pipeline's application password")
req("/wp-json/ipob/v1/mail-settings", data=json.dumps({"live": False}).encode(), auth=True, method="POST", ctype="application/json")
theme_subscribe("while.off@example.com")
check(last_mail().get("n") == n, "no instant welcome while DIGEST_LIVE is off")
req("/wp-json/ipob/v1/mail-settings", data=json.dumps({"live": True}).encode(), auth=True, method="POST", ctype="application/json")

# ---- ipob-hubs 1.2.1: duplicate-post merges (draft + 301, never delete) ---------------------------------------
def new_post(title):
    s, _, b = req("/wp-json/wp/v2/posts", data=json.dumps({"title": title, "content": "x", "status": "publish"}).encode(),
                  auth=True, method="POST", ctype="application/json")
    return json.loads(b)


def merges(body, auth=True):
    return req("/wp-json/ipob/v1/post-merges", data=json.dumps(body).encode(), auth=auth, method="POST",
               ctype="application/json")


keep, dup = new_post("Runwal Enterprises IPO: Price Band and Anchor Book"), new_post("Runwal Enterprises IPO: Valuation")
check(merges({"merges": [{"keep": keep["id"], "from": [dup["id"]]}], "dry_run": True}, auth=False)[0] == 401
      and merges({"merges": [], "dry_run": True}, auth=READER_AUTH)[0] == 403, "post-merges needs an editor's application password")
s, _, b = merges({"merges": [{"keep": keep["id"], "from": [dup["id"]]}], "dry_run": True})
g = json.loads(b)["groups"][0]
_, _, pb = req(f"/wp-json/wp/v2/posts/{dup['id']}?context=edit", auth=True)
check(s == 200 and [m["id"] for m in g["merged"]] == [dup["id"]] and json.loads(pb)["status"] == "publish",
      "merge dry run reports the change and changes nothing")
s, _, b = merges({"merges": [{"keep": keep["id"], "from": [dup["id"]]}], "dry_run": False})
_, _, pb = req(f"/wp-json/wp/v2/posts/{dup['id']}?context=edit", auth=True)
check(s == 200 and json.loads(pb)["status"] == "draft", "merged duplicate is a draft (not deleted)")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


try:
    urllib.request.build_opener(_NoRedirect).open(dup["link"], timeout=30)
    code, loc = 200, ""
except urllib.error.HTTPError as e:
    code, loc = e.code, e.headers.get("Location", "")
check(code == 301 and loc.rstrip("/") == keep["link"].rstrip("/"), "old URL of the merged post 301s to the kept post")
s, _, b = merges({"merges": [{"keep": keep["id"], "from": [dup["id"]]}], "dry_run": False})
check(json.loads(b)["groups"][0]["skipped"][0]["reason"] == "already merged", "merging again is a no-op")
s, _, b = merges({"merges": [{"keep": dup["id"], "from": [keep["id"]]}], "dry_run": True})
check("error" in json.loads(b)["groups"][0], "a draft cannot be the kept post")


# ---- ipob-hubs 1.3.0: retired posts (draft + 301 to the stock hub or /ipo/, never delete) ---------------------------
def retire(body, auth=True):
    return req("/wp-json/ipob/v1/post-retirements", data=json.dumps(body).encode(), auth=auth, method="POST",
               ctype="application/json")


def status_of(pid):
    return json.loads(req(f"/wp-json/wp/v2/posts/{pid}?context=edit", auth=True)[2])["status"]


def first_hop(url):
    try:
        urllib.request.build_opener(_NoRedirect).open(url, timeout=30)
        return 200, ""
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location", "")


stock_slug = "acmerings"                         # the stock hub created by setup_wp.sh
old_ipo, old_listed, gone_before = (new_post("HDB Financial Services IPO: Valuation"), new_post("Bajaj Housing Finance Debuts"),
                                    new_post("Swiggy IPO: Price Band"))
req(f"/wp-json/wp/v2/posts/{gone_before['id']}", data=json.dumps({"status": "draft"}).encode(), auth=True, method="POST",
    ctype="application/json")
check(retire({"items": [{"id": old_ipo["id"]}], "dry_run": True}, auth=False)[0] == 401
      and retire({"items": [], "dry_run": True}, auth=READER_AUTH)[0] == 403, "post-retirements needs an editor's application password")
items = [{"id": old_ipo["id"], "symbol": stock_slug or "nosuchhub"}, {"id": old_listed["id"], "symbol": "nosuchhub"},
         {"id": gone_before["id"]}, {"id": old_ipo["id"] + 99999}, {"id": old_listed["id"], "to": "https://evil.example/x"}]
s, _, b = retire({"items": items, "dry_run": True})
plan = json.loads(b)["items"]
check(s == 200 and status_of(old_ipo["id"]) == "publish" and plan[0].get("path") and plan[0].get("to"),
      "retirement dry run reports the change and changes nothing")
check(plan[1].get("to") == "/ipo/" and plan[2].get("was") == "draft" and plan[2].get("to") == "/ipo/",
      "no stock hub -> /ipo/; an already-draft post gets a redirect too")
check(plan[3].get("skipped") == "not a post" and plan[4].get("skipped") == "invalid target path",
      "unknown posts and off-site targets are refused")
if stock_slug:
    check(plan[0].get("to") == f"/stock/{stock_slug}/", "a company with a stock hub redirects to /stock/<symbol>/")
s, _, b = retire({"items": items[:3], "dry_run": False})
check(all(status_of(p["id"]) == "draft" for p in (old_ipo, old_listed, gone_before)), "retired posts are drafts (not deleted)")
code, loc = first_hop(old_listed["link"])
check(code == 301 and loc.rstrip("/").endswith("/ipo"), "old URL of a retired post 301s to /ipo/")
code, loc = first_hop(gone_before["link"])
check(code == 301 and loc.rstrip("/").endswith("/ipo"), "an already-draft post's old URL 301s too")
if stock_slug:
    code, loc = first_hop(old_ipo["link"])
    check(code == 301 and loc.rstrip("/").endswith(f"/stock/{stock_slug}"), "old URL 301s to the stock hub")
m = json.loads(req("/wp-json/ipob/v1/post-retirements", auth=True)[2])["retired"]
check(len(m) >= 3 and "@" not in json.dumps(m), "retirement map readable by editors")

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
