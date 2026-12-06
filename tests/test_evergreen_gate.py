"""Explainer titles must not be held to the single-issue IPO economics rule.

15 Nov 2026: the 17:07 slot published nothing because two evergreen explainers were rejected with
"IPO article missing mandatory lot-size / retail / HNI investment economics". The gate decides
"is this an IPO article?" from the title, and the explainer titles contained "ipo listing" / "gmp".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import content.article_generator as AG

# Carries GMP (so the IPO branch reaches the lot-size rule) but deliberately contains no
# lot-size / retail-minimum / HNI economics wording.
_SENTENCES = [
    "According to NSE filings, the settlement cycle for this process now completes in three working days and the desk reviewed each stage carefully in the note",
    "Data from BSE trackers show GMP drifting through the session as dealers quoted indicative premiums and the desk recorded every print in its log",
    "The desk notes that allotment messaging reaches investors only after the registrar finalises the basis of allotment for the offer",
    "Research from the exchange shows that demat credit lands before the listing session opens and the desk tracked each stage of that sequence",
    "According to the registrar, the refund process begins once the basis is finalised and the desk set out that sequence for readers",
    "Data from the exchange shows the listing session opens after the credit is confirmed and the desk recorded the timing for each stage",
    "The note explains that the settlement cycle shortened after SEBI mandated a compressed timeline for primary market transactions",
    "According to broker notes, the sequence is now filing, allotment, credit and listing and the desk walked through each step",
    "Data from the depositories show that credited units appear before the listing bell and the desk verified that ordering",
    "Research from the exchange shows the desk reviewed each stage carefully so readers can trace the timeline themselves",
    "Research from the exchange shows the desk compared the old four day cycle with the three day cycle and set out both timelines for readers",
    "According to the registrar, investors see the credit in their demat account before the listing bell rings and the desk explained that ordering",
    "Data from the depositories show the credit lands on the working day before listing and the desk verified that sequencing for the note",
    "The note explains that SEBI shortened the cycle so that funds and securities move faster and the desk tracked each stage of that change",
]
# One <p> per sentence: the source-attribution check matches "According to|data from|..." up to the
# next "<", so a single paragraph yields only one attribution.
CONTENT = "<p>MUMBAI / NEW DELHI — " + _SENTENCES[0] + ".</p>" + "".join(
    f"<p>{s}.</p>" for s in _SENTENCES[1:])

IPO_TITLE = "Karamtara Engineering IPO opens today: price band and subscription status"
EXPLAINER_TITLES = [
    "SEBI T+3 IPO Listing Cycle Explained: Allotment Timelines, Demat Credit",
    "How Grey Market Premium (GMP) Works: Kostak, Subject to Sauda & Counterparty Risk",
    "What Is an SME IPO: Basics for Retail Investors",
]


def _check(title):
    return AG.validate_article_facts({"title": title, "content_html": CONTENT}, None, None)


def test_real_ipo_article_still_requires_lot_economics():
    ok, why = _check(IPO_TITLE)
    assert not ok, "an IPO article without lot economics must be rejected"
    assert "lot-size" in why, why


def test_explainer_titles_are_not_held_to_ipo_economics():
    for title in EXPLAINER_TITLES:
        ok, why = _check(title)
        assert "lot-size" not in why, f"{title!r} was held to the IPO economics rule: {why}"


def test_explainer_regex_matches_the_observed_failures():
    import re
    pat = re.compile(r"\b(explained|explainer|guide|basics|primer|handbook|understanding|versus|vs)\b"
                     r"|\bhow\b|\bwhat (is|are)\b|all you need to know")
    assert pat.search("SEBI T+3 IPO Listing Cycle Explained: Allotment Timelines".lower())
    assert pat.search("How Grey Market Premium (GMP) Works".lower())
    assert pat.search("What Is an SME IPO".lower())
    # a genuine single-issue headline must NOT be treated as an explainer
    assert not pat.search(IPO_TITLE.lower())
    assert not pat.search("SRIT India IPO opens today: price band and subscription status".lower())
