"""
Welcome series for new subscribers (tools/welcome_series.py, .github/workflows/welcome.yml):

  Day 0  What to expect (Morning Brief, IPO alerts, Sunday roundup) and how to set preferences.
  Day 2  How to use IPO pages and the ticker previews, plus our best explainers (allotment, why GMP is
         unofficial, SME vs Mainboard), picked from the guides category.
  Day 5  Follow an IPO you care about, and opt in to the Sunday roundup.

"New" = first seen on the subscriber list after the series went live (the first live run records everyone
already subscribed as done). Each stage has a window (day 0: 0-1 days after sign-up, day 2: 2-4, day 5: 5-9).
Day 0 is never skipped: an active subscriber with no welcome yet gets it on the next run, and stages whose window
already started are then marked done. A missed Day 2 / Day 5 window is skipped. At most one welcome email per run.
State (first-seen date + stages sent, by SHA-256 hash only) lives in ipob-mail 1.4.0 (/ipob/v1/mail-welcome).
"""
from __future__ import annotations

import datetime as _dt
from typing import Dict, List, Optional

from mailer import brief as mb
from mailer import links, render, settings

STAGES = (0, 2, 5)
WINDOWS = {0: (0, 1), 2: (2, 4), 5: (5, 9)}
GUIDE_TOPICS = (
    ("allotment", "How IPO allotment works", "Lots, the lottery for retail investors and what happens to your blocked money."),
    ("GMP", "What GMP is, and why it is unofficial", "The grey market premium is unofficial and unregulated: an informal number, not a forecast."),
    ("SME", "SME vs Mainboard IPOs", "Different exchanges' platforms, lot sizes, rules and risks."),
)
SUBJECTS = {
    0: "Welcome to IPO Bulletin: here's what to expect",
    2: "Getting the most from IPO pages (and three explainers worth a read)",
    5: "Follow the IPOs you care about",
}


def due_stage(first: str, sent: List[int], today: _dt.date) -> Optional[int]:
    """The welcome stage to send today, or None. An active subscriber who has had no welcome at all always gets Day 0
    (the fallback for a missed instant welcome, however late); after that, a stage whose window has passed is skipped."""
    try:
        age = (today - _dt.date.fromisoformat(first)).days
    except (TypeError, ValueError):
        return None
    if not sent and age >= 0:
        return 0
    for stage in STAGES:
        lo, hi = WINDOWS[stage]
        if stage not in sent and lo <= age <= hi:
            return stage
    return None


def guides(fetch=None, campaign: str = "welcome") -> List[Dict]:
    """Three explainers from the guides category (search by topic); site search as the fallback link."""
    fetch = fetch or mb.ltd.http_get_json
    cat = mb.guides_category_id(fetch)
    out, used = [], set()
    for term, title, blurb in GUIDE_TOPICS:
        url = f"{settings.SITE_URL}/?s={term}"
        params = {"search": term, "per_page": 3, "_fields": "title,link"}
        if cat:
            params["categories"] = cat
        found = mb._wp_get("wp/v2/posts", params, fetch)
        hit = next((p for p in found or [] if isinstance(p, dict) and p.get("link") and p["link"] not in used), None) \
            if isinstance(found, list) else None
        if hit:                                   # one explainer per topic, never the same article twice
            url = hit["link"]
            used.add(url)
            title = render.clean_text((hit.get("title") or {}).get("rendered"), 100) or title
        out.append({"title": title, "summary": blurb, "url": links.with_utm(url, campaign)})
    return out


def content(stage: int, fetch=None) -> Dict:
    """Stage content shared by every recipient (links get UTM tags; personal links are added at render)."""
    campaign = f"welcome-day{stage}"
    site = settings.SITE_URL
    c = {"stage": stage, "campaign": campaign, "subject": SUBJECTS[stage]}
    if stage == 0:
        c["preheader"] = "One short email each morning at 07:30 IST. You choose what else you get."
        c["items"] = [
            {"title": "Morning Brief, every day at about 07:30 IST",
             "summary": "Today's IPO dates, an unofficial GMP snapshot and the top stories. Five minutes, no noise."},
            {"title": "IPO alerts, if you want them",
             "summary": "A short email when an IPO opens, when allotment is out and on listing day. At most 3 a day. Off until you turn them on."},
            {"title": "Sunday roundup, if you want it",
             "summary": "The week's most important IPO stories in one email. Also off until you turn it on."},
        ]
        c["cta"] = {"label": "Choose your emails", "personal": "preferences"}
    elif stage == 2:
        c["preheader"] = "IPO pages put dates, price band, subscription and every story in one place."
        c["items"] = [
            {"title": "Every IPO has its own page",
             "summary": "Dates, price band, lot size, subscription by day and all our coverage in order. Browse them all.",
             "url": links.with_utm(f"{site}/ipo/", campaign)},
            {"title": "Hover or tap the ticker",
             "summary": "Names in the market ticker at the top of the site open a quick preview with the latest stories for that index or stock."},
        ]
        c["guides"] = guides(fetch, campaign)
        c["cta"] = {"label": "Browse IPO pages", "url": links.with_utm(f"{site}/ipo/", campaign)}
    else:
        c["preheader"] = "Get an email only when the IPOs you care about open, allot and list."
        c["items"] = [
            {"title": "Follow an IPO",
             "summary": "Open any IPO page and use the Follow box. You'll get an email when it opens, when allotment is out and on listing day, nothing else.",
             "url": links.with_utm(f"{site}/ipo/?status=open", campaign)},
            {"title": "The Sunday roundup",
             "summary": "Prefer one email a week? Tick the Sunday roundup on your preferences page (it's off unless you choose it)."},
        ]
        c["cta"] = {"label": "See open IPOs", "url": links.with_utm(f"{site}/ipo/?status=open", campaign)}
    return c


def render_welcome(c: Dict, email: str, secret: str = None, site: str = None) -> tuple:
    subj = c["subject"]
    ctx = render.base_context(email, subj, c["preheader"], "Welcome", secret, site)
    cta = dict(c["cta"])
    if cta.get("personal") == "preferences":
        cta["url"] = ctx["preferences_url"]
    items = [{"url": "", **it} for it in c["items"]]
    ctx.update({"stage": c["stage"], "items": items, "guides": c.get("guides", []), "cta": cta})
    html_out, text_out = render.render("welcome", ctx)
    return subj, html_out, text_out


def skipped_with_late_day0(first: str, today: _dt.date) -> List[int]:
    """Stages to mark as done when Day 0 goes out late, so Day 2 / Day 5 don't follow it within the hour."""
    try:
        age = (today - _dt.date.fromisoformat(first)).days
    except (TypeError, ValueError):
        return []
    return [st for st in STAGES if st and age >= WINDOWS[st][0]]


# Day 0 is also sent instantly by WordPress (ipob-mail 1.8.0) right after the homepage sign-up. It uses this exact
# rendering with the personal links as placeholders, bundled in wp-plugin/ipob-mail/templates/welcome-day0.json
# (tools/build_welcome_template.py; a test fails if the bundled copy differs from this).
TOKENS = {
    "unsubscribe_url": "%%UNSUBSCRIBE_URL%%",
    "preferences_url": "%%PREFERENCES_URL%%",
    "share_url": "%%SHARE_URL%%",
    "forward_url": "%%FORWARD_URL%%",
}


def day0_template() -> Dict:
    """{'subject', 'html', 'text'} for day 0 with %%…%% placeholders for the reader's signed links."""
    c = content(0)
    ctx = render.base_context("reader@example.invalid", c["subject"], c["preheader"], "Welcome", "x", settings.SITE_URL)
    ctx.update(TOKENS)
    cta = dict(c["cta"], url=TOKENS["preferences_url"])
    ctx.update({"stage": 0, "items": [{"url": "", **it} for it in c["items"]], "guides": [], "cta": cta})
    html_out, text_out = render.render("welcome", ctx)
    return {"subject": c["subject"], "html": html_out, "text": text_out}
