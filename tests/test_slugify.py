#!/usr/bin/env python3
"""P4 tests: 25 real titles plus 5 HTML-entity titles, plus the rule checks.

Run as script: python tests/test_slugify.py
Run as pytest:  python -m pytest tests/test_slugify.py -q
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from slugify import slugify  # noqa: E402

TITLES = [
    "Ravita Engg IPO price band ₹105 to ₹112",
    "Core4 Engineers IPO subscription status day 2",
    "NSE network security review brokers",
    "BSE market sell off equities slump",
    "Jio Platforms IPO GMP today",
    "Paras Healthcare IPO allotment status",
    "Upcoming IPO list 2026 Mainboard SME",
    "Acme Universal IPO review strengths risks",
    "Sahajanand Medical Technologies DRHP filed",
    "Bombay Coated & Special Steels IPO dates price band lot size",
    "Ajwa Projects SME IPO opens 26 Oct 2026",
    "Wiscon Enviro IPO GMP and subscription",
    "Carver Roboweld IPO listing date",
    "Tonbo Imaging IPO anchor investor details",
    "Zetwerk Manufacturing IPO RHP filed with SEBI",
    "Bonfiglioli India IPO basis of allotment",
    "SFC Environmental IPO refund credit of shares",
    "MK Sons IPO grey market premium live",
    "Eaaa India Alternatives IPO RHP TBA update",
    "BLS Polymers IPO financials objects of the issue",
    "Core4 Engineers Limited IPO how to apply ASBA UPI",
    "Paras Healthcare IPO listing gain analysis",
    "Jio Platforms IPO cut-off price explained",
    "Acme Universal IPO minimum investment lot size",
    "Ravita Engineering IPO oversubscription 4x retail NII QIB",
]


# 5 titles with HTML-entity leftovers (&#8217; &#8216; &#038;) that previously
# produced buggy slugs containing 8217 / 8216 / 038 digit artifacts.
# Matches the exact bad-slug patterns called out in ORDER_N18 Stage 1.
HTML_ENTITY_TITLES = [
    "Shah Investor&#8217;s Home Valuation",
    "SEBI &#8216;dilatory tactic&#8217; remark",
    "China&#8217;s central bank global",
    "Indian indices market terminal signals &#038; key triggers",
    "Understanding anchor investors allocation &#038; lock-in rules",
]


def test_html_entities_decoded():
    """HTML entities must be decoded before slugifying — no 8217/8216/038 artifacts."""
    for raw in HTML_ENTITY_TITLES:
        slug, rule = slugify(raw, used=set())
        assert "8217" not in slug, f"entity 8217 leaked: {slug!r} from {raw!r}"
        assert "8216" not in slug, f"entity 8216 leaked: {slug!r} from {raw!r}"
        assert not slug.endswith("-038"), f"entity 038 leaked: {slug!r} from {raw!r}"
        assert "038" not in slug.split("-"), f"entity 038 leaked: {slug!r} from {raw!r}"
        assert not re.search(r"\d{4}-s-", slug), f"digit-s artifact: {slug!r} from {raw!r}"
        assert "&" not in slug and "₹" not in slug
        assert "amp" not in slug.split("-")


def test_html_entities_dropped_apostrophe():
    """Apostrophe (straight or curly) is dropped, joining words: china's -> chinas."""
    for apostrophe in ("'", "\u2019", "\u2018"):
        slug, _ = slugify(f"China{apostrophe}s central bank global", used=set())
        assert "8217" not in slug
        assert slug == "chinas-central-bank-global", f"got {slug!r}"


def test_ampersand_becomes_and():
    """An unescaped & (from &#038;/&amp; after html.unescape) becomes 'and' then drops as stopword."""
    slug, _ = slugify("Bombay Coated & Special Steels IPO", used=set())
    assert "038" not in slug
    assert "&" not in slug
    assert "amp" not in slug.split("-")


def test_shah_investors_home_valuation():
    """&#8217; (curly apostrophe) decoded then dropped: Shah Investor's -> shah-investors-home-valuation."""
    raw = "Shah Investor&#8217;s Home Valuation"
    slug, _ = slugify(raw, used=set())
    assert "8217" not in slug
    assert "investor" in slug
    assert slug == "shah-investors-home-valuation", f"got {slug!r}"


def test_sp_500_ticker():
    """S&P (ticker ampersand) merges to SP, number 500 is kept: sp-500, not s-p."""
    slug, _ = slugify("S&P 500", used=set())
    assert slug == "sp-500", f"got {slug!r}"


if __name__ == "__main__":
    checks = 0
    fails = 0
    for title in TITLES:
        used = set()
        slug, rule = slugify(title, 0, used)
        checks += 1
        ok = True
        if not slug or slug != slug.lower():
            ok = False
        if len(slug) > 60:
            ok = False
        if any(ch in slug for ch in ("₹", "%", "&", " ", "_")):
            ok = False
        if slug.count("-") >= 6:
            ok = False  # more than 6 words
        if not ok:
            fails += 1
            print(f"FAIL {title!r} -> {slug!r} ({rule})")
        else:
            print(f"PASS {slug!r} ({rule})")

    # the rupee sign becomes 'rs'
    s, r = slugify("Ravita Engg IPO ₹105 to ₹112", used=set())
    checks += 1
    if "rs" in s and "105" not in s.split("-")[-1]:
        print("PASS rupee -> rs, trailing number dropped")
    else:
        fails += 1
        print(f"FAIL rupee rule: {s!r}")

    # no duplicate within one run
    used = set()
    s1, _ = slugify("Same Company Name Here", 1, used)
    s2, _ = slugify("Same Company Name Here", 2, used)
    checks += 1
    if s1 != s2:
        print("PASS duplicates get disambiguated")
    else:
        fails += 1
        print(f"FAIL duplicate: {s1} == {s2}")

    # HTML entity titles must produce clean slugs with no artifacts
    for raw in HTML_ENTITY_TITLES:
        s, _ = slugify(raw, used=set())
        checks += 1
        bad = [p for p in ("8217", "8216", "038") if p in s]
        if not bad and not re.search(r"\d{4}-s-", s) and not s.endswith("-038"):
            print(f"PASS html-entity {raw[:40]:40s} -> {s}")
        else:
            fails += 1
            print(f"FAIL html-entity {raw[:40]:40s} -> {s}  artifacts={bad}")

    print(f"\n{checks} checks, {fails} failures")
    sys.exit(1 if fails else 0)
