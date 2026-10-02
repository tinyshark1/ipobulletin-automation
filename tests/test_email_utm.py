"""GA4 UTM tags on every ipobulletin.com link in our emails (clicks show as Email, not Direct)."""
import html
import re
from urllib.parse import parse_qs, urlsplit

from mailer import links, render, welcome, winback

SITE = "https://ipobulletin.com"
SECRET = "unit-secret"
EMAIL = "reader@example.com"


def hrefs(html_out):
    return [html.unescape(u) for u in re.findall(r'href="([^"]*)"', html_out)]


def own(urls):
    return [u for u in urls if urlsplit(u).hostname in ("ipobulletin.com", "www.ipobulletin.com")]


def test_keeps_existing_params_and_replaces_old_utm():
    out = links.tag_html('<a href="https://ipobulletin.com/ipo/?status=open&amp;utm_campaign=old">x</a>', "welcome", SITE)
    q = parse_qs(urlsplit(hrefs(out)[0]).query)
    assert q == {"status": ["open"], "utm_source": ["newsletter"], "utm_medium": ["email"], "utm_campaign": ["welcome"]}
    assert "&amp;utm_medium=email" in out                               # still valid HTML


def test_leaves_unsubscribe_preferences_referral_and_other_sites_alone():
    unsub = links.unsubscribe_url(EMAIL, SECRET, SITE)
    prefs = links.preferences_url(EMAIL, SECRET, SITE)
    share = links.share_url(EMAIL, SECRET, SITE)
    for url in (unsub, prefs, share, "https://www.sebi.gov.in/x?a=1", "mailto:contact@ipobulletin.com"):
        body = f'<a href="{html.escape(url)}">x</a>'
        assert links.tag_html(body, "morning_brief", SITE) == body
        assert links.tag_text(f"See {url}.", "morning_brief", SITE) == f"See {url}."


def test_plain_text_links_are_tagged():
    out = links.tag_text("Read it: https://ipobulletin.com/a-story/?p=1.\n", "ipo_alert", SITE)
    assert out == ("Read it: https://ipobulletin.com/a-story/?p=1&utm_source=newsletter&utm_medium=email"
                   "&utm_campaign=ipo_alert.\n")


def check(html_out, text_out, campaign):
    urls = hrefs(html_out)
    tagged = [u for u in own(urls) if "/email/" not in u and "ref=" not in u]   # referral link keeps its own tags
    assert tagged, "expected links to our site"
    for u in tagged:
        q = parse_qs(urlsplit(u).query)
        assert (q["utm_source"], q["utm_medium"], q["utm_campaign"]) == (["newsletter"], ["email"], [campaign]), u
    for u in own(urls):
        if "/email/" in u:
            assert "utm_" not in u, u                                   # unsubscribe / preferences untouched
    for u in re.findall(r"https://ipobulletin\.com\S*", text_out):
        if "/email/" not in u and "ref=" not in u:
            assert f"utm_campaign={campaign}" in u, u


def test_every_mail_type_gets_its_campaign():
    _, h, t = render.render_alert({"title": "Acme IPO opens", "link": f"{SITE}/acme-ipo/", "excerpt": "Opens today."},
                                  EMAIL, SECRET, SITE)
    check(h, t, "ipo_alert")
    for stage in welcome.STAGES:
        c = welcome.content(stage, fetch=lambda url: [])
        _, h, t = welcome.render_welcome(c, EMAIL, SECRET, SITE)
        check(h, t, "welcome")
    _, h, t = winback.render_winback(EMAIL, SECRET, SITE)
    check(h, t, "winback")
    assert links.CAMPAIGNS == {"brief": "morning_brief", "weekly": "weekly", "welcome": "welcome", "alert": "ipo_alert",
                               "event_alert": "ipo_alert", "winback": "winback"}


def test_brief_weekly_and_event_alert_campaigns():
    import brief_fixture as fx
    from mailer import brief as mb
    from mailer import event_alerts as ea
    _, h, t = mb.render_brief(mb.collect(fx.NOW, fx.make_fetch()), EMAIL, SECRET, fx.SITE)
    check(h, t, "morning_brief")
    _, h, t = mb.render_brief(mb.collect(fx.NOW, fx.make_fetch(), weekly=True), EMAIL, SECRET, fx.SITE)
    check(h, t, "weekly")
    alert = ea.collect(list(ea.KIND_EVENT), fx.NOW, fx.make_fetch())
    assert alert["events"]
    _, h, t = ea.render_alert(alert, alert["events"], EMAIL, SECRET, fx.SITE)
    check(h, t, "ipo_alert")
