"""
Renders subscriber emails from mailer/templates (Jinja2, autoescaped). Every email gets:
  * a hidden preheader first in <body> (so the inbox preview is the summary, not the logo alt text),
  * the shared footer: Team IPO Bulletin, postal address, grievance contact, short disclaimer and visible
    Unsubscribe / Manage preferences links (also sent as List-Unsubscribe headers, see mailer/links.py),
  * a plain-text part.
No author byline and no verification badges.
"""
import html
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from mailer import links, settings

TEMPLATES = Path(__file__).resolve().parent / "templates"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
# Invisible filler after the preheader so clients don't pull body text into the preview line.
PREHEADER_PAD = Markup("&#847;&zwnj;&nbsp;" * 60)

_ENV_HTML = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=select_autoescape(["html"]),
                        undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
_ENV_TEXT = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=False,
                        undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True)


def inr(value, symbol: str = "\u20b9") -> str:
    """1180 -> ₹1,180; -12 -> -₹12 (sign before the symbol)."""
    v = float(value)
    return ("-" if v < 0 else "") + symbol + f"{abs(v):,.0f}"


for _env in (_ENV_HTML, _ENV_TEXT):
    _env.filters["inr"] = inr

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def clean_text(value, limit: int = 0) -> str:
    """Plain text from WP-rendered strings: strip tags, undo (double) HTML escaping, collapse whitespace.
    Autoescaping then escapes exactly once, so 'IPO News &amp;amp; Analysis' shows as 'IPO News & Analysis'."""
    s = _TAG_RE.sub(" ", str(value or ""))
    for _ in range(3):
        unescaped = html.unescape(s)
        if unescaped == s:
            break
        s = unescaped
    s = _WS_RE.sub(" ", s).strip()
    if limit and len(s) > limit:
        cut = s[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:-–— ")
        s = cut + "…"
    return s


def footer_context(email: str, secret: str = None, site: str = None) -> dict:
    return {
        "unsubscribe_url": links.unsubscribe_url(email, secret, site),
        "preferences_url": links.preferences_url(email, secret, site),
        "share_url": links.share_url(email, secret, site),
        "forward_url": links.forward_mailto(email, secret, site),
        "brand": settings.BRAND,
        "postal_address": settings.POSTAL_ADDRESS,
        "grievance_email": settings.GRIEVANCE_EMAIL,
    }


def base_context(email: str, subject: str, preheader: str, kicker: str, secret: str = None, site: str = None) -> dict:
    ctx = {
        "subject": subject,
        "preheader": clean_text(preheader, 150),
        "preheader_pad": PREHEADER_PAD,
        "kicker": kicker,
        "masthead": "IPO Bulletin",
        "home_url": site or settings.SITE_URL,
        "logo_url": settings.LOGO_URL,
        "font": FONT,
    }
    ctx.update(footer_context(email, secret, site))
    return ctx


def render(template: str, ctx: dict) -> tuple:
    """(html, text) for templates/<template>.html and .txt. Every link to our site gets GA4 UTM tags for the mail
    type (links.CAMPAIGNS); unsubscribe / preference links and the referral share link stay as they are."""
    html_out = _ENV_HTML.get_template(f"{template}.html").render(**ctx)
    text_out = _ENV_TEXT.get_template(f"{template}.txt").render(**ctx)
    campaign = links.CAMPAIGNS["weekly" if template == "brief" and ctx.get("weekly") else template]
    site = ctx.get("home_url")
    return links.tag_html(html_out, campaign, site), links.tag_text(text_out, campaign, site)


def render_alert(post: dict, email: str, secret: str = None, site: str = None) -> tuple:
    """Single-story email. post: title, link, excerpt/summary, category (WP-rendered strings are fine).
    Returns (subject, html, text)."""
    title = clean_text(post.get("title"), 200)
    summary = clean_text(post.get("summary") or post.get("excerpt"), 300)
    subject = title
    ctx = base_context(email, subject, summary or title, "Alert", secret, site)
    ctx.update({
        "title": title,
        "summary": summary,
        "category": clean_text(post.get("category"), 40),
        "link": links.with_utm(post.get("link") or ctx["home_url"], "alert"),
    })
    html_out, text_out = render("alert", ctx)
    return subject, html_out, text_out
