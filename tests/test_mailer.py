"""Subscriber email: EMAIL_MODE gate, template fixes, unsubscribe links/headers, sending (no network)."""
import email
import re

import pytest

from mailer import alerts, links, render, send, settings, subscribers

SECRET = "unit-secret"
SITE = "https://ipobulletin.com"
POST = {
    "title": "Oura IPO &amp;#8211; listing delayed",
    "link": "https://ipobulletin.com/ipo-news-analysis/oura-ipo-listing-delayed/",
    "excerpt": "<p>Oura has pushed its listing to Monday after a technical glitch &amp;amp; exchange review.</p>",
    "category": "IPO News &amp;amp; Analysis",
}


# ---- EMAIL_MODE --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("value,expected", [(None, "digest"), ("", "digest"), ("bogus", "digest"),
                                            ("off", "off"), ("INSTANT", "instant"), (" digest ", "digest")])
def test_email_mode_defaults_to_digest(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("EMAIL_MODE", raising=False)
    else:
        monkeypatch.setenv("EMAIL_MODE", value)
    assert settings.email_mode() == expected


@pytest.mark.parametrize("mode", ["off", "digest", None])
def test_no_per_post_email_unless_instant(monkeypatch, mode):
    if mode is None:
        monkeypatch.delenv("EMAIL_MODE", raising=False)
    else:
        monkeypatch.setenv("EMAIL_MODE", mode)
    called = []
    monkeypatch.setattr(alerts, "get_sender", lambda: called.append("sender"))
    monkeypatch.setattr(subscribers, "active_subscribers", lambda: called.append("subs"))
    assert alerts.on_post_published(1, "t", "u")["sent"] == 0
    assert called == []


def test_legacy_wp_broadcast_refused_in_digest(monkeypatch):
    monkeypatch.delenv("EMAIL_MODE", raising=False)
    import urllib.request
    from publisher import subscriber_notifier
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: pytest.fail("legacy endpoint called"))
    assert subscriber_notifier.dispatch_post_notification(1, "t", "u") is False


def test_instant_needs_secret_and_transport(monkeypatch, capsys):
    monkeypatch.setenv("EMAIL_MODE", "instant")
    monkeypatch.delenv("MAIL_LINK_SECRET", raising=False)
    assert alerts.on_post_published(1, "t", "u")["sent"] == 0
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    for k in ("SMTP_USER", "SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    assert alerts.on_post_published(1, "t", "u")["sent"] == 0
    assert "no mail transport" in capsys.readouterr().out


def _instant(monkeypatch, tmp_path, readers=("a.reader@example.com", "b.reader@example.com"), live=True):
    monkeypatch.setenv("EMAIL_MODE", "instant")
    monkeypatch.setenv("MAIL_LINK_SECRET", SECRET)
    monkeypatch.delenv("ALERTS_PER_DAY", raising=False)
    monkeypatch.setattr(alerts, "SENT_FILE", tmp_path / "alert_sends.json")
    box = send.OutboxSender()
    monkeypatch.setattr(alerts, "get_sender", lambda: box)
    asked = []
    monkeypatch.setattr(subscribers, "audience", lambda kind: asked.append(kind) or list(readers))
    monkeypatch.setattr(alerts, "post_is_live", lambda pid: live)
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    return box, asked


def test_instant_sends_only_to_opted_in_readers_and_logs_counts(monkeypatch, capsys, tmp_path):
    box, asked = _instant(monkeypatch, tmp_path)
    res = alerts.on_post_published(7, POST["title"], POST["link"], POST["excerpt"], POST["category"])
    assert asked == ["alerts"] and res["sent"] == 2 and len(box.sent) == 2      # opt-in audience, not everyone
    assert box.sent[0].headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    out = capsys.readouterr().out
    assert "@example.com" not in out and "sent 2, failed 0" in out
    assert "@" not in (tmp_path / "alert_sends.json").read_text(encoding="utf-8")                  # hashes only


def test_instant_alerts_capped_at_3_per_reader_per_day(monkeypatch, tmp_path):
    box, _ = _instant(monkeypatch, tmp_path, readers=("a.reader@example.com",))
    sent = [alerts.on_post_published(i, POST["title"], POST["link"])["sent"] for i in range(5)]
    assert sent == [1, 1, 1, 0, 0] and len(box.sent) == 3


def test_no_alert_for_a_post_that_is_no_longer_published(monkeypatch, tmp_path):
    box, _ = _instant(monkeypatch, tmp_path, live=False)
    assert alerts.on_post_published(7, POST["title"], POST["link"])["sent"] == 0 and box.sent == []


def test_failed_sends_never_touch_subscribers(monkeypatch):
    """A failed send (auth error, refused recipient, 5xx at send time) only counts as failed; it never
    unsubscribes, suppresses or deactivates anyone. Only process_bounces (hard-bounce DSN) may do that."""
    import smtplib
    for name in ("active_subscribers", "audience"):
        monkeypatch.setattr(subscribers, name, lambda *a, **k: pytest.fail("send path touched the subscriber list"))

    class Failing:
        name = "smtp"

        def open(self):
            pass

        def send(self, m):
            raise smtplib.SMTPRecipientsRefused({m.to: (550, b"mailbox unavailable")})

        def close(self):
            pass
    monkeypatch.setattr(send.time, "sleep", lambda s: None)
    res = send.send_all([send.Message("x@example.com", "s", "<p>h</p>", "t")], Failing(), throttle=0)
    assert res["sent"] == 0 and res["failed"] == 1
    import inspect
    src = inspect.getsource(send)
    assert "suppress" not in src and "mail-bounces" not in src and "unsubscribe(" not in src


# ---- template ----------------------------------------------------------------------------------------------
def _alert():
    return render.render_alert(POST, "a.reader@example.com", SECRET, SITE)


def test_alert_has_no_byline_or_badge_and_footer_is_team():
    subject, html_out, text_out = _alert()
    for body in (html_out, text_out):
        assert "Raj" not in body and "Founder" not in body and "Lead Financial Editor" not in body
        assert "VERIFIED" not in body.upper()
        assert "Team IPO Bulletin" in body
        assert "Kenduadih, Dhanbad, Jharkhand 828116" in body
        assert "grievance@ipobulletin.com" in body
        assert "not investment advice" in body and "not registered with SEBI" in body and "unofficial" in body
    assert not subject.startswith("[IPO Bulletin Alert]")


def test_entities_are_unescaped_once_then_escaped_once():
    subject, html_out, text_out = _alert()
    assert subject == "Oura IPO – listing delayed"
    assert "IPO News &amp; Analysis" in html_out and "&amp;amp;" not in html_out and "&AMP;" not in html_out
    assert "IPO News & Analysis" in text_out
    assert "glitch & exchange" in text_out and "<p>" not in text_out


def test_preheader_is_first_and_hidden_so_logo_alt_does_not_leak():
    _, html_out, _ = _alert()
    body = html_out.split("<body", 1)[1]
    first_div = re.search(r"<div[^>]*>(.*?)</div>", body, re.S)
    assert "display:none" in first_div.group(0)
    assert first_div.group(1).startswith("Oura has pushed its listing to Monday")
    assert body.index("display:none") < body.index('alt="IPO Bulletin"')


def test_visible_unsubscribe_and_preferences_links():
    _, html_out, text_out = _alert()
    unsub = links.unsubscribe_url("a.reader@example.com", SECRET, SITE)
    prefs = links.preferences_url("a.reader@example.com", SECRET, SITE)
    assert ">Unsubscribe</a>" in html_out and ">Manage preferences</a>" in html_out
    assert unsub.replace("&", "&amp;") in html_out and prefs.replace("&", "&amp;") in html_out
    assert unsub in text_out and prefs in text_out


def test_light_default_with_dark_mode_and_size():
    _, html_out, _ = _alert()
    assert "background:#ffffff" in html_out and "prefers-color-scheme: dark" in html_out
    assert 'name="color-scheme" content="light dark"' in html_out
    assert len(html_out.encode()) < 100_000
    assert "utm_source=newsletter" in html_out and "utm_campaign=ipo_alert" in html_out


# ---- links -------------------------------------------------------------------------------------------------
def test_token_matches_plugin_algorithm():
    import hashlib
    import hmac
    exp = hmac.new(b"s", b"ipob-mail:reader@example.com", hashlib.sha256).hexdigest()[:32]
    assert links.token(" Reader@Example.com ", "s") == exp


def test_unsubscribe_headers(monkeypatch):
    monkeypatch.setattr(settings, "UNSUBSCRIBE_MAILTO", "")
    h = links.list_unsubscribe_headers("r@example.com", SECRET, SITE)
    assert h["List-Unsubscribe"].startswith("<https://ipobulletin.com/email/unsubscribe/?e=")
    assert "mailto:" not in h["List-Unsubscribe"]
    monkeypatch.setattr(settings, "UNSUBSCRIBE_MAILTO", "unsubscribe@ipobulletin.com")
    assert ", <mailto:unsubscribe@ipobulletin.com?subject=unsubscribe>" in links.list_unsubscribe_headers("r@example.com", SECRET, SITE)["List-Unsubscribe"]


def test_utm_only_on_own_links():
    assert links.with_utm("https://www.ipobulletin.com/x/?utm_source=old&a=1", "brief").endswith("a=1&utm_source=newsletter&utm_medium=email&utm_campaign=brief")
    assert links.with_utm("https://nseindia.com/x", "brief") == "https://nseindia.com/x"
    assert links.with_utm("https://evil-ipobulletin.com/x", "brief") == "https://evil-ipobulletin.com/x"


# ---- subscribers -------------------------------------------------------------------------------------------
def test_subscriber_parsing_and_suppression():
    data = {"subscribers": [{"email": " A@Example.com "}, {"email": "a@example.com"}, {"email": "junk"}, {"x": 1}]}
    emails = subscribers.parse_subscribers(data)
    assert emails == ["a@example.com"]
    sup = subscribers.parse_suppressions({"hashes": [links.email_hash("a@example.com"), "nothex"]})
    assert subscribers.filter_active(emails + ["b@example.com"], sup) == ["b@example.com"]


def test_active_subscribers_none_when_suppression_list_missing(monkeypatch):
    calls = iter([{"subscribers": [{"email": "a@example.com"}]}, RuntimeError("404")])

    def fake(path):
        v = next(calls)
        if isinstance(v, Exception):
            raise v
        return v
    monkeypatch.setattr(subscribers, "_get_json", fake)
    assert subscribers.active_subscribers() is None


# ---- sending -----------------------------------------------------------------------------------------------
def _msg(to="r@example.com"):
    _, h, t = render.render_alert(POST, to, SECRET, SITE)
    return send.Message(to, "Subject", h, t, links.list_unsubscribe_headers(to, SECRET, SITE))


def test_mime_has_both_parts_and_one_click_headers():
    m = email.message_from_bytes(send.build_mime(_msg()).as_bytes())
    assert m["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert m["From"] == "IPO Bulletin <news@ipobulletin.com>"
    assert m["Reply-To"] == "contact@ipobulletin.com"
    assert {p.get_content_type() for p in m.walk()} >= {"text/plain", "text/html"}


def test_throttle_and_count_only_logging(capsys):
    box, waits = send.OutboxSender(), []
    res = send.send_all([_msg("a@example.com"), _msg("b@example.com"), _msg("c@example.com")], box, throttle=2, sleep=waits.append)
    assert res["sent"] == 3 and waits == [2, 2]
    assert "@example.com" not in capsys.readouterr().out


def test_failures_logged_by_type_without_addresses(capsys):
    class Boom(send.OutboxSender):
        def send(self, msg):
            raise RuntimeError(f"rejected {msg.to}")
    res = send.send_all([_msg("a@example.com")], Boom(), throttle=0)
    out = capsys.readouterr().out
    assert res["failed"] == 1 and "RuntimeError=1" in out and "@" not in out


def test_transport_selection(monkeypatch):
    for k in ("SMTP_USER", "SMTP_PASSWORD", "NEWS_SMTP_PASSWORD", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    assert send.get_sender() is None
    monkeypatch.setenv("SMTP_USER", "u")
    monkeypatch.setenv("SMTP_PASSWORD", "p")
    assert send.get_sender() is None                     # the old alerts@ secrets alone send nothing
    monkeypatch.setenv("NEWS_SMTP_PASSWORD", "n")
    assert send.get_sender().name == "smtp"
    monkeypatch.setenv("SMTP_HOST", "")
    assert send.SmtpSender().host == "smtp.ionos.com"
    monkeypatch.setenv("BREVO_API_KEY", "k")
    assert send.get_sender().name == "brevo"
    monkeypatch.setenv("MAIL_TRANSPORT", "smtp")
    assert send.get_sender().name == "smtp"


def test_brevo_payload_carries_headers_and_text(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", "k")
    p = send.BrevoSender().payload(_msg())
    assert p["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert p["textContent"] and p["htmlContent"] and p["sender"]["email"] == "news@ipobulletin.com"


# ---- sender: news@ only (no fallback) ----------------------------------------------------------------------
class FakeSMTP:
    accept = {}
    sent = []

    def __init__(self, *a, **k):
        pass

    def starttls(self, **k):
        pass

    def login(self, user, password):
        if FakeSMTP.accept.get(user) != password:
            import smtplib
            raise smtplib.SMTPAuthenticationError(535, b"auth failed")
        self.user = user

    def send_message(self, m):
        FakeSMTP.sent.append(m["From"])

    def quit(self):
        pass


@pytest.fixture
def fake_smtp(monkeypatch):
    for k in ("SMTP_USER", "SMTP_PASSWORD", "NEWS_SMTP_PASSWORD", "NEWS_SMTP_USER", "BREVO_API_KEY", "MAIL_TRANSPORT"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(send.smtplib, "SMTP", FakeSMTP)
    FakeSMTP.sent = []
    return FakeSMTP


def test_sender_defaults():
    assert settings.FROM_NAME == "IPO Bulletin" and settings.FROM_ADDRESS == "news@ipobulletin.com"
    assert settings.REPLY_TO == "contact@ipobulletin.com"


def test_news_mailbox_is_primary(fake_smtp, monkeypatch, capsys):
    monkeypatch.setenv("NEWS_SMTP_PASSWORD", "n-secret")
    monkeypatch.setenv("SMTP_USER", "alerts@ipobulletin.com")
    monkeypatch.setenv("SMTP_PASSWORD", "a-secret")
    fake_smtp.accept = {"news@ipobulletin.com": "n-secret", "alerts@ipobulletin.com": "a-secret"}
    res = send.send_all([_msg()], send.get_sender(), throttle=0)
    assert res["sent"] == 1 and fake_smtp.sent == ["IPO Bulletin <news@ipobulletin.com>"]
    out = capsys.readouterr().out
    assert "WARNING" not in out and "secret" not in out
    assert "SMTP login OK (smtp.ionos.com:587); sending as IPO Bulletin <news@ipobulletin.com>" in out


def test_news_only_no_fallback_mailbox(fake_smtp, monkeypatch, capsys):
    monkeypatch.setenv("SMTP_USER", "alerts@ipobulletin.com")                # old secrets are ignored
    monkeypatch.setenv("SMTP_PASSWORD", "a-secret")
    fake_smtp.accept = {"alerts@ipobulletin.com": "a-secret"}
    assert send.get_sender() is None                                        # no news@ password -> nothing sent
    monkeypatch.setenv("NEWS_SMTP_PASSWORD", "wrong")
    fake_smtp.accept = {"news@ipobulletin.com": "right", "alerts@ipobulletin.com": "a-secret"}
    res = send.send_all([_msg(), _msg("b@example.com")], send.get_sender(), throttle=0)
    assert res["sent"] == 0 and fake_smtp.sent == []
    out = capsys.readouterr().out
    assert "login for news@ failed; nothing sent" in out and "wrong" not in out and "a-secret" not in out


def test_all_logins_fail_sends_nothing(fake_smtp, monkeypatch, capsys):
    monkeypatch.setenv("NEWS_SMTP_PASSWORD", "wrong")
    fake_smtp.accept = {}
    res = send.send_all([_msg()], send.get_sender(), throttle=0)
    assert res["sent"] == 0 and res["failed"] == 1 and "SMTPAuthenticationError 535" in capsys.readouterr().out


# ---- link secret: GitHub override, else fetched from ipob-mail ---------------------------------------------
def test_link_secret_env_override_wins(monkeypatch):
    monkeypatch.setenv("MAIL_LINK_SECRET", "env-secret-value")
    monkeypatch.setattr(settings, "_fetch_link_secret", lambda: pytest.fail("fetched despite override"))
    assert settings.link_secret() == "env-secret-value"


def test_link_secret_fetched_once_and_never_printed(monkeypatch, capsys):
    monkeypatch.delenv("MAIL_LINK_SECRET", raising=False)
    calls = []
    monkeypatch.setattr(settings, "_fetch_link_secret", lambda: calls.append(1) or "f" * 64)
    assert settings.link_secret() == "f" * 64 and settings.link_secret() == "f" * 64
    assert calls == [1]
    out = capsys.readouterr().out
    assert "from WordPress" in out and "f" * 64 not in out


def test_link_secret_unavailable_means_empty(monkeypatch, capsys):
    monkeypatch.delenv("MAIL_LINK_SECRET", raising=False)

    def boom():
        import urllib.error
        raise urllib.error.HTTPError("u", 401, "no", {}, None)
    monkeypatch.setattr(settings, "_fetch_link_secret", boom)
    assert settings.link_secret() == ""
    assert "HTTPError 401" in capsys.readouterr().out


def test_fetch_needs_wordpress_credentials(monkeypatch):
    from conftest import REAL_FETCH_LINK_SECRET
    monkeypatch.delenv("WORDPRESS_APP_PASSWORD", raising=False)
    assert REAL_FETCH_LINK_SECRET() == ""                       # no credentials -> no request at all


def test_links_use_the_fetched_secret(monkeypatch):
    monkeypatch.delenv("MAIL_LINK_SECRET", raising=False)
    monkeypatch.setattr(settings, "_fetch_link_secret", lambda: "s" * 64)
    assert links.unsubscribe_url("r@example.com", site=SITE) == links.unsubscribe_url("r@example.com", "s" * 64, SITE)
