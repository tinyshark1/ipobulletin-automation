"""
Evergreen IPO-education bank (publishing guarantee, item 2): used only in recovery mode, after the widened news
search found nothing, so a valid candidate always exists. Explainers only: no single issue, company, GMP figure,
price band or calendar date. Each topic is offered at most once in REPEAT_DAYS (data/evergreen_used.json) and
never when a site post from the last REPEAT_DAYS already covers it (same distinctive words or a near-duplicate
title). The listed-company gate, date grounding and quality gate still run on every article.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
USED = ROOT / "data" / "evergreen_used.json"
REPEAT_DAYS = 14
CATEGORY = "IPO Guides"
SOURCE = "IPO Bulletin Research Bureau"
BRIEF = ("Evergreen investor-education explainer for Indian retail investors. It is not about any single IPO or "
         "company: do not name a live issue, do not quote a GMP, price band, subscription figure or listing gain, and "
         "do not state calendar dates (describe timelines as T+1, T+3 and so on). Explain the rule or process, how it "
         "works step by step, a worked example with round illustrative numbers clearly labelled as illustrative, "
         "common mistakes and a short FAQ. Cite SEBI, NSE and BSE as the rule-makers where relevant.")

# (topic, headline). Topic names are the "entity" the same-topic checks compare.
TOPICS = [
    ("IPO Application via UPI", "How to Apply for an IPO with UPI: Mandate, Blocking & Common Errors"),
    ("ASBA Process", "ASBA Explained: How Your Bank Blocks Funds for an IPO Application"),
    ("IPO Allotment Status Check", "How to Check IPO Allotment Status on Registrar, NSE and BSE Sites"),
    ("Retail Lottery Allotment", "Why Retail IPO Allotment Is a Lottery: The Minimum-Lot Rule Explained"),
    ("IPO Lot Size Basics", "IPO Lot Size and Minimum Investment: How the Numbers Are Set"),
    ("Price Band and Cut-off Price", "Price Band vs Cut-off Price: What Ticking 'Cut-off' Really Means"),
    ("Book Building Process", "Book Building in IPOs: How Demand Discovers the Final Issue Price"),
    ("Fixed Price vs Book Built Issues", "Fixed-Price vs Book-Built IPOs: Key Differences for Investors"),
    ("Anchor Investor Portion", "Anchor Investors in IPOs: Allocation Rules and Why They Matter"),
    ("QIB NII Retail Quotas", "QIB, NII and Retail Quotas: How an IPO Is Split Between Investor Classes"),
    ("Small and Big NII Categories", "sNII vs bNII: The Two HNI Categories in Indian IPOs Explained"),
    ("Employee Reservation Quota", "Employee Quota in IPOs: Discounts, Limits and Eligibility"),
    ("Shareholder Reservation Quota", "Shareholder Quota in IPOs: How Parent-Company Investors Get a Separate Pool"),
    ("Offer for Sale vs Fresh Issue", "Offer for Sale vs Fresh Issue: Where Your IPO Money Actually Goes"),
    ("DRHP vs RHP", "DRHP vs RHP: What Changes Between the Draft and the Final Prospectus"),
    ("Reading an RHP", "How to Read an RHP: The 10 Sections Every IPO Investor Should Check"),
    ("Objects of the Issue", "'Objects of the Issue': Reading How a Company Plans to Use IPO Funds"),
    ("Risk Factors Section", "IPO Risk Factors Section: Separating Boilerplate from Real Warnings"),
    ("Promoter Lock-in Rules", "Promoter Lock-in After an IPO: SEBI's Minimum Contribution Rules"),
    ("Pre-IPO Shareholder Lock-in", "Pre-IPO Shareholder Lock-in: Why Supply Can Rise Months After Listing"),
    ("T+3 Listing Timeline", "The T+3 IPO Timeline Day by Day: Close, Allotment, Refund, Listing"),
    ("IPO Refund and Unblocking", "IPO Refunds and UPI Unblocking: When Your Money Comes Back"),
    ("Special Pre-open Session", "Listing-Day Special Pre-open Session: How the Opening Price Is Found"),
    ("Listing Day Price Bands", "Listing-Day Price Bands and Circuit Limits for New Shares"),
    ("SME IPO Basics", "SME IPOs Explained: NSE Emerge, BSE SME and How They Differ from Mainboard"),
    ("SME Migration to Mainboard", "How SME-Listed Companies Migrate to the Mainboard"),
    ("Market Maker in SME IPOs", "Market Makers in SME IPOs: What They Do and Why It Matters"),
    ("Grey Market Basics", "What the Grey Market Is, and Why It Is Unofficial and Unregulated"),
    ("Subscription Data Reading", "How to Read IPO Subscription Data by Category and Day"),
    ("Oversubscription Meaning", "What 'Oversubscribed 50 Times' Means for Your Chance of Allotment"),
    ("Valuation with PE Ratio", "Valuing an IPO with P/E: Comparing an Issue Price to Listed Peers"),
    ("EV to EBITDA in IPOs", "EV/EBITDA for IPO Investors: A Plain-English Guide"),
    ("Price to Book for Lenders", "Price-to-Book for Bank and NBFC IPOs: Why Lenders Are Valued Differently"),
    ("Return on Net Worth", "RoNW and RoE in a Prospectus: Reading Return Ratios Correctly"),
    ("Restated Financials", "Restated Financial Statements in an RHP: What 'Restated' Means"),
    ("Key Performance Indicators Disclosure", "KPIs in IPO Documents: How SEBI Makes Companies Disclose Them"),
    ("Weighted Average Cost of Acquisition", "WACA in IPOs: What Pre-IPO Investors Paid vs the Issue Price"),
    ("Basis for Issue Price", "'Basis for Issue Price' Section: How Companies Justify Their Valuation"),
    ("Related Party Transactions", "Related-Party Transactions in an IPO Prospectus: What to Look For"),
    ("Contingent Liabilities", "Contingent Liabilities in an RHP: Hidden Risks on the Balance Sheet"),
    ("Litigation Disclosures", "Outstanding Litigation in IPO Documents: When It Matters"),
    ("Promoter Holding After IPO", "Promoter Holding After an IPO: Why the Post-Issue Stake Matters"),
    ("Minimum Public Shareholding", "Minimum Public Shareholding Rules: The 25% Requirement Explained"),
    ("Demat Account for IPOs", "Demat and Trading Accounts for IPOs: What You Need Before You Apply"),
    ("PAN and Multiple Applications", "One PAN, One Application: SEBI's Rule on Multiple IPO Bids"),
    ("Bid Modification and Cancellation", "Modifying or Cancelling an IPO Bid Before the Issue Closes"),
    ("UPI Mandate Expiry", "UPI Mandate Expired? Common IPO Payment Failures and Fixes"),
    ("Applying in Family Accounts", "Applying for an IPO from Family Members' Accounts: Rules and Limits"),
    ("Tax on Listing Gains", "Tax on IPO Listing Gains: Short-Term vs Long-Term Capital Gains"),
    ("Tax on Selling IPO Shares Later", "Holding IPO Shares Longer: How the Tax Treatment Changes"),
    ("IPO vs FPO", "IPO vs FPO: How a Follow-on Public Offer Differs"),
    ("Rights Issue Basics", "Rights Issues Explained: How They Differ from IPOs"),
    ("OFS Through Stock Exchange", "Offer for Sale via the Stock Exchange: The OFS Window Explained"),
    ("REIT and InvIT IPOs", "REIT and InvIT IPOs: How Unit Offers Differ from Share IPOs"),
    ("Merchant Bankers Role", "Book-Running Lead Managers: What Merchant Bankers Do in an IPO"),
    ("Registrar to the Issue", "The IPO Registrar's Job: Allotment, Refunds and Investor Queries"),
    ("SEBI Observation Letter", "SEBI Observations on a DRHP: What the Approval Step Means"),
    ("Draft Paper Validity", "How Long a SEBI Nod Lasts and What Happens If a Company Waits"),
    ("Confidential Pre-filing Route", "Confidential Pre-filing of IPO Papers: How the Route Works"),
    ("Retail Investor Checklist", "An IPO Checklist for Retail Investors Before Applying"),
    ("Listing Gain vs Long-Term Holding", "Listing Gains vs Long-Term Holding: Two Ways to Approach IPOs"),
    ("Post-Listing Lock-in Expiry Effects", "What Happens to a Stock When IPO Lock-ins Expire"),
    ("IPO Grading History", "IPO Grading in India: Why It Was Made Optional"),
    ("Price Band Revision", "Why Companies Revise an IPO Price Band, and What It Signals"),
    ("Issue Extension and Withdrawal", "When an IPO Is Extended or Withdrawn: Investor Rights"),
    ("Minimum Subscription Rule", "The 90% Minimum Subscription Rule and What Happens If It Is Missed"),
]


def topic_id(topic: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


def _words(text: str) -> set:
    generic = {"the", "and", "of", "for", "in", "a", "an", "ipo", "ipos", "explained", "basics", "rules", "how",
               "what", "to", "vs", "with", "your", "is", "on", "by"}
    return {w for w in re.findall(r"[a-z0-9+]+", (text or "").lower()) if w not in generic and len(w) > 2}


def load_used(path: Path = None) -> Dict[str, str]:
    try:
        return json.loads((path or USED).read_text(encoding="utf-8"))
    except Exception:
        return {}


def mark_used(topic: str, today: _dt.date = None, path: Path = None) -> None:
    path = path or USED
    used = load_used(path)
    used[topic_id(topic)] = (today or _dt.date.today()).isoformat()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(sorted(used.items())), indent=1) + "\n", encoding="utf-8")
    except Exception as e:
        print(f"[EVERGREEN] usage not saved ({type(e).__name__})")


def covered(topic: str, headline: str, titles: Iterable[str], near_dup: Optional[Callable] = None) -> bool:
    """A recent title already covers the topic: all its distinctive words, or a near-duplicate headline."""
    want = _words(topic)
    for t in titles:
        if want and want <= _words(t):
            return True
    return bool(near_dup and near_dup(headline, list(titles)))


def candidates(n: int, titles: Iterable[str], today: _dt.date = None, used: Dict[str, str] = None,
               near_dup: Optional[Callable] = None) -> List[Dict]:
    """Up to n bank topics not used in REPEAT_DAYS and not covered by `titles`, least recently used first."""
    today = today or _dt.date.today()
    used = load_used() if used is None else used
    titles = list(titles)
    out = []

    def last_used(t):
        return used.get(topic_id(t[0]), "0000-00-00")
    for topic, headline in sorted(TOPICS, key=last_used):
        when = used.get(topic_id(topic))
        if when and (today - _dt.date.fromisoformat(when)).days < REPEAT_DAYS:
            continue
        if covered(topic, headline, titles, near_dup):
            continue
        out.append(item(topic, headline, today))
        if len(out) >= n:
            break
    return out


def item(topic: str, headline: str, today: _dt.date = None) -> Dict:
    today = today or _dt.date.today()
    slug = topic_id(topic)
    return {"source": SOURCE, "title": headline, "company": topic, "entity": topic, "category": CATEGORY,
            "evergreen": True, "summary": BRIEF, "tags": ["IPO Guide", "Investor Education", topic],
            "url": f"https://ipobulletin.com/research-desk/{slug}-{today:%Y%m%d}",
            "verified_dossier": {"entity": topic, "original_title": headline, "status": "EVERGREEN_GUIDE",
                                 "corroborated_sources": ["SEBI ICDR Regulations", "NSE", "BSE"],
                                 "ground_truth_snippets": [BRIEF]}}


def recent_titles(days: int = REPEAT_DAYS) -> List[str]:
    """Site titles from the last `days` (live REST) plus the local publish database."""
    titles: List[str] = []
    try:
        from quality import publish_rules as rules
        titles += [p.get("title", "") for p in rules.recent_site_posts(days * 24)]
    except Exception:
        pass
    try:
        from quality.prepublish_gate import recent_titles_from_db
        titles += recent_titles_from_db()
    except Exception:
        pass
    return [t for t in titles if t]
