"""Forward to a friend: referral code, share link and footer (ipob-mail 1.6.0 counts the sign-ups)."""
import hashlib
import hmac
from urllib.parse import parse_qs, unquote, urlsplit

from mailer import links, render

SECRET = "unit-secret"


def test_ref_code_is_hmac_and_not_the_address():
    code = links.ref_code("Reader@Example.com ", SECRET)
    want = hmac.new(SECRET.encode(), b"ipob-ref:reader@example.com", hashlib.sha256).hexdigest()[:12]
    assert code == want and len(code) == 12 and code != links.ref_code("other@example.com", SECRET)


def test_share_and_forward_links():
    share = links.share_url("r@example.com", SECRET, "https://ipobulletin.com")
    q = parse_qs(urlsplit(share).query)
    assert share.startswith("https://ipobulletin.com/?") and q["ref"] == [links.ref_code("r@example.com", SECRET)]
    assert q["utm_campaign"] == ["forward"] and "r@example.com" not in share
    fwd = links.forward_mailto("r@example.com", SECRET, "https://ipobulletin.com")
    assert fwd.startswith("mailto:?subject=") and share in unquote(fwd) and "r%40example.com" not in fwd


def test_every_email_footer_has_forward_and_share():
    ctx = render.base_context("r@example.com", "S", "p", "k", SECRET, "https://ipobulletin.com")
    ctx.update({"title": "T", "summary": "s", "category": "c", "link": "https://ipobulletin.com/x/"})
    html_out, text_out = render.render("alert", ctx)
    assert "Forward to a friend</a>" in html_out and "?ref=" in html_out and "mailto:?subject=" in html_out
    assert "Share your link: https://ipobulletin.com/?ref=" in text_out
