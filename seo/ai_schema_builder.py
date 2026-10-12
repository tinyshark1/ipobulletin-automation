"""AI & Search Engine Schema.org Structured Data Generator.

Generates Google Rich Results and Generative AI (ChatGPT, Perplexity, Gemini, Claude)
friendly JSON-LD schemas:
- NewsArticle: Authority signals, datelines, publisher credentials, author desk.
- FAQPage: Direct question/answer extraction for AI Overviews and Perplexity citation cards.
- FinancialProduct: Ticker, price bands, currency, and market metadata.
- BreadcrumbList: Category hierarchy for enhanced SERP rich snippets.
"""

import json
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

SITE_NAME = "IPO Bulletin"
SITE_URL = "https://ipobulletin.com"
PUBLISHER_LOGO = "https://ipobulletin.com/wp-content/uploads/2024/09/cropped-ipobulletin-logo.png"

# Single source of truth for the honest named-editor identity, matching the author/
# reviewedBy blocks below exactly. Other modules (e.g. run_pipeline.py's WordPress author
# profile sync) import these so the schema, the visible on-page byline, and the /author/
# archive bio never drift out of sync with each other.
AUTHOR_NAME = "Team IPO Bulletin"
AUTHOR_DESCRIPTION = (
    "The IPO Bulletin editorial team. Articles are prepared with AI assistance from public "
    "exchange filings, offer documents and market trackers, and are informational only; "
    "IPO Bulletin is not a SEBI-registered investment adviser or research analyst."
)

BRAND_ALTERNATE_NAMES = [
    "IPOBulletin",
    "ipobulletin.com",
    "IPO Bulletin India",
    "www.ipobulletin.com",
    "the ipo bulletin",
]

PRIMARY_SITELINK_HUBS = [
    {
        "name": "Live IPO Calendar 2026",
        "url": f"{SITE_URL}/ipo-calendar/",
        "description": "Live Indian IPO Calendar for Mainboard and SME IPOs on NSE and BSE with open dates, close dates, price bands, lot size, and T+3 listing schedule.",
    },
    {
        "name": "Open & Upcoming IPOs",
        "url": f"{SITE_URL}/open-ipos/",
        "description": "Currently open Mainboard and SME IPOs in India, IPOs opening next, live subscription status, price bands, and SEBI DRHP/RHP pipeline.",
    },
    {
        "name": "Live IPO GMP Today",
        "url": f"{SITE_URL}/gmp-updates/",
        "description": "Daily IPO Grey Market Premium (GMP) today, upper price bands, and estimated listing gains for active and upcoming Mainboard and SME IPOs.",
    },
    {
        "name": "Check IPO Allotment Status",
        "url": f"{SITE_URL}/check-allotment/",
        "description": "Check Mainboard and SME IPO allotment status online by PAN, Application Number, or DP ID on Link Intime (MUFG), KFintech, Bigshare, BSE, and NSE.",
    },
    {
        "name": "Recently Listed IPOs",
        "url": f"{SITE_URL}/listed-ipos/",
        "description": "Track recently listed Mainboard and SME IPOs on NSE and BSE with issue price vs. listing open price, listing day gains %, and 52-week returns.",
    },
    {
        "name": "Live Indian Market Indices",
        "url": f"{SITE_URL}/indian-indices/",
        "description": "Real-time Indian stock market indices including NIFTY 50, BSE SENSEX, Nifty Bank, Nifty IT, Midcap 100, Smallcap, and India VIX.",
    },
]


def build_brand_authority_schema(site_url: str = SITE_URL) -> Dict[str, Any]:
    """
    Builds the canonical Brand Entity + Indented Sitelinks Schema.org @graph for Google & Bing.
    Explicitly links 'IPO Bulletin', 'IPOBulletin', and 'ipobulletin.com' via WebSite,
    NewsMediaOrganization, SearchAction, and SiteNavigationElement nodes.
    """
    base = site_url.rstrip("/")
    nav_elements = [
        {
            "@type": "SiteNavigationElement",
            "@id": f"{base}/#sitelink-{idx}",
            "position": idx,
            "name": hub["name"],
            "description": hub["description"],
            "url": hub["url"],
        }
        for idx, hub in enumerate(PRIMARY_SITELINK_HUBS, start=1)
    ]

    org_node = {
        "@type": ["NewsMediaOrganization", "Organization"],
        "@id": f"{base}/#organization",
        "name": SITE_NAME,
        "legalName": SITE_NAME,
        "alternateName": BRAND_ALTERNATE_NAMES,
        "url": f"{base}/",
        "description": (
            "India's independent IPO news and primary market equity research desk — tracking live IPO GMP today, "
            "upcoming Mainboard and SME IPO calendars, QIB/NII/Retail subscription status, Link Intime and KFintech "
            "allotment portals, and NSE/BSE listing gains."
        ),
        "logo": {
            "@type": "ImageObject",
            "@id": f"{base}/#logo",
            "url": f"{base}/wp-content/themes/ipobulletin-v3.9.2/assets/logo-icon.png",
            "contentUrl": f"{base}/wp-content/themes/ipobulletin-v3.9.2/assets/logo-icon.png",
            "caption": "IPO Bulletin (ipobulletin.com)",
        },
        "sameAs": [
            "https://x.com/ipobulletin",
            "https://news.google.com/publications/ipobulletin",
        ],
        "publishingPrinciples": f"{base}/about-us/",
        "correctionsPolicy": f"{base}/contact-us/",
        "ethicsPolicy": f"{base}/disclaimer/",
        "actionableFeedbackPolicy": f"{base}/contact-us/",
        "areaServed": {"@type": "Country", "name": "India"},
        "knowsAbout": [
            "Initial Public Offering (IPO)",
            "Mainboard IPO India",
            "SME IPO India",
            "IPO Grey Market Premium (GMP)",
            "IPO Subscription Status",
            "IPO Allotment Status",
            "SEBI DRHP and RHP Filings",
            "NSE India",
            "BSE India",
        ],
        "contactPoint": [
            {
                "@type": "ContactPoint",
                "contactType": "editorial",
                "email": "editorial@ipobulletin.com",
                "url": f"{base}/contact-us/",
                "availableLanguage": ["en-IN", "en"],
            },
            {
                "@type": "ContactPoint",
                "contactType": "customer support",
                "email": "data@ipobulletin.com",
                "url": f"{base}/contact-us/",
                "availableLanguage": ["en-IN", "en"],
            },
            {
                "@type": "ContactPoint",
                "contactType": "public relations",
                "email": "press@ipobulletin.com",
                "url": f"{base}/contact-us/",
                "availableLanguage": ["en-IN", "en"],
            },
            {
                "@type": "ContactPoint",
                "contactType": "grievance redressal officer",
                "email": "grievance@ipobulletin.com",
                "url": f"{base}/contact-us/",
                "availableLanguage": ["en-IN", "en"],
            },
        ],
    }

    website_node = {
        "@type": "WebSite",
        "@id": f"{base}/#website",
        "url": f"{base}/",
        "name": SITE_NAME,
        "alternateName": BRAND_ALTERNATE_NAMES,
        "description": (
            "Track live IPO GMP today, upcoming Mainboard & SME IPO calendar, QIB/NII/Retail subscription status, "
            "Link Intime & KFintech allotment check, and NSE/BSE listing gains on IPO Bulletin (ipobulletin.com)."
        ),
        "inLanguage": "en-IN",
        "publisher": {"@id": f"{base}/#organization"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"{base}/?s={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
        "hasPart": [{"@id": item["@id"]} for item in nav_elements],
    }

    sitelinks_list_node = {
        "@type": "ItemList",
        "@id": f"{base}/#sitelinks",
        "name": "IPO Bulletin Primary Navigation Sitelinks",
        "itemListElement": nav_elements,
    }

    return {
        "@context": "https://schema.org",
        "@graph": [org_node, website_node, sitelinks_list_node],
    }


def build_brand_authority_jsonld_tag(site_url: str = SITE_URL) -> str:
    """Returns a compact <script type='application/ld+json'> tag containing the Brand Authority & Sitelinks @graph."""
    schema_obj = build_brand_authority_schema(site_url=site_url)
    return (
        '<script type="application/ld+json" id="ipob-brand-authority-schema">'
        + json.dumps(schema_obj, ensure_ascii=False, separators=(",", ":"))
        + "</script>"
    )


def extract_faqs_from_html(content_html: str) -> List[Dict[str, str]]:
    """
    Extracts FAQ questions and answers from article HTML.
    Supports <h3>Question?</h3> <p>Answer</p> as well as <strong>Question?</strong> Answer.
    """
    faqs = []
    # Pattern 1: <h3>Question?</h3> followed by <p>Answer</p>
    matches = re.findall(
        r'<h3[^>]*>((?:(?!</?h3).){0,300}?\?)\s*</h3>\s*<p[^>]*>(.*?)</p>',
        content_html,
        re.DOTALL | re.IGNORECASE
    )
    for q, a in matches:
        clean_q = re.sub(r'<[^>]+>', '', q).strip()
        clean_a = re.sub(r'<[^>]+>', '', a).strip()
        if len(clean_q) > 10 and len(clean_a) > 20:
            faqs.append({"question": clean_q, "answer": clean_a})

    # Pattern 2: <strong>Question?</strong> followed by answer within <p> or <li>
    if len(faqs) < 2:
        p2 = re.findall(
            r'<(?:p|li)[^>]*>\s*<strong>(.*?\?.*?)</strong>\s*[:—\-]?\s*(.*?)</(?:p|li)>',
            content_html,
            re.DOTALL | re.IGNORECASE
        )
        for q, a in p2:
            clean_q = re.sub(r'<[^>]+>', '', q).strip()
            clean_a = re.sub(r'<[^>]+>', '', a).strip()
            if len(clean_q) > 10 and len(clean_a) > 20:
                if not any(f["question"] == clean_q for f in faqs):
                    faqs.append({"question": clean_q, "answer": clean_a})

    return faqs[:6]

def extract_ipo_metrics_from_html(content_html: str) -> Dict[str, Any]:
    """Extracts structured IPO metrics from article HTML tables and narrative."""
    metrics = {}
    # Price band
    pb_match = re.search(
        r'(?:Price Band|Issue Price|Price Range)[^<\d]*?(?:₹|Rs\.?)?\s*(\d+(?:,\d+)?)\s*(?:-|to)\s*(?:₹|Rs\.?)?\s*(\d+(?:,\d+)?)',
        content_html,
        re.I
    )
    if pb_match:
        metrics["priceRange"] = f"₹{pb_match.group(1)} - ₹{pb_match.group(2)}"
        metrics["minPrice"] = pb_match.group(1).replace(",", "")
        metrics["maxPrice"] = pb_match.group(2).replace(",", "")

    # Issue size
    size_match = re.search(
        r'(?:Total Issue Size|Issue Size)[^<\d]*?(?:₹|Rs\.?)?\s*(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:Cr|Crore)',
        content_html,
        re.I
    )
    if size_match:
        metrics["issueSize"] = f"₹{size_match.group(1)} Crore"

    # Lot size
    lot_match = re.search(
        r'(?:Lot Size|Minimum Lot)[^<\d]*?(\d+)\s*(?:Shares|Equity)?',
        content_html,
        re.I
    )
    if lot_match:
        metrics["lotSize"] = f"{lot_match.group(1)} Shares"

    # Dates
    open_m = re.search(
        r'(?:Open(?:ing)? Date|Issue Opens)[^<a-zA-Z]*?([A-Za-z]+\s+\d{1,2},\s*\d{4})',
        content_html,
        re.I
    )
    if open_m:
        metrics["openingDate"] = open_m.group(1)

    close_m = re.search(
        r'(?:Clos(?:ing|e)? Date|Issue Closes)[^<a-zA-Z]*?([A-Za-z]+\s+\d{1,2},\s*\d{4})',
        content_html,
        re.I
    )
    if close_m:
        metrics["closingDate"] = close_m.group(1)

    listing_m = re.search(
        r'(?:Listing Date|Tentative Listing)[^<a-zA-Z]*?([A-Za-z]+\s+\d{1,2},\s*\d{4})',
        content_html,
        re.I
    )
    if listing_m:
        metrics["listingDate"] = listing_m.group(1)

    # Minimum Retail Application
    retail_m = re.search(
        r'(?:Minimum Retail Investment|Retail (?:Minimum|1 Lot))[^<\d]*?(?:₹|Rs\.?)?\s*(\d+(?:,\d+)?)',
        content_html,
        re.I
    )
    if retail_m:
        metrics["retailMin"] = f"₹{retail_m.group(1)}"

    return metrics


def build_schema_jsonld(
    title: str,
    url: str,
    excerpt: str,
    content_html: str,
    category: str = "IPO News & Analysis",
    image_url: Optional[str] = None,
    date_published: Optional[str] = None,
    ticker: Optional[str] = None,
    entity: Optional[str] = None,
    ipo_data: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Builds a multi-entity Schema.org JSON-LD graph tailored for Google Rich Results
    and Generative AI indexing engines (ChatGPT Search, Perplexity, Gemini).
    """
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")
    pub_date = date_published or now_iso

    # 1. NewsArticle Schema with Deep E-E-A-T signals
    news_article = {
        "@type": "NewsArticle",
        "@id": f"{url}#article",
        "isPartOf": {"@type": "WebPage", "@id": url},
        "headline": title[:110],
        "description": excerpt or title,
        "datePublished": pub_date,
        "dateModified": now_iso,
        "mainEntityOfPage": url,
        "inLanguage": "en-IN",
        "speakable": {
            "@type": "SpeakableSpecification",
            "cssSelector": [".entry-title", ".ipob-post-excerpt", ".ipo-direct-answer", ".ipo-key-takeaways", "h1", ".lead"]
        },
        "publisher": {
            "@type": "Organization",
            "name": SITE_NAME,
            "url": SITE_URL,
            "logo": {
                "@type": "ImageObject",
                "url": PUBLISHER_LOGO,
                "width": 600,
                "height": 60
            },
            "sameAs": [
                "https://x.com/ipobulletin",
                "https://news.google.com/publications/ipobulletin"
            ]
        },
        "author": {
            "@type": "Organization",
            "name": AUTHOR_NAME,
            "url": f"{SITE_URL}/about-us/",
            "description": AUTHOR_DESCRIPTION
        },
        "articleSection": category,
    }

    if image_url:
        news_article["image"] = [image_url]

    # Neil Patel Element 5 & 6: Machine-Validated Authority Citations, Mentions & DefinedTerm Glossary
    try:
        from seo.neilpatel_elements import (
            extract_defined_terms,
            extract_primary_citations,
            extract_structured_datasets,
        )
        cit_data = extract_primary_citations(content_html)
        if cit_data.get("citations"):
            news_article["citation"] = cit_data["citations"]
        if cit_data.get("mentions"):
            news_article["mentions"] = cit_data["mentions"]

        about_nodes: List[Dict[str, Any]] = []
        if entity:
            about_nodes.append({"@type": "Organization", "name": entity})
        defined_terms = extract_defined_terms(content_html)
        if defined_terms:
            about_nodes.extend(defined_terms[:4])
        if about_nodes:
            news_article["about"] = about_nodes
    except Exception:
        extract_structured_datasets = None  # type: ignore

    graph = [news_article]

    # 2. BreadcrumbList Schema
    cat_slug = category.lower().replace(" & ", "-").replace(" ", "-")
    breadcrumb = {
        "@type": "BreadcrumbList",
        "@id": f"{url}#breadcrumb",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": 1,
                "name": "Home",
                "item": SITE_URL
            },
            {
                "@type": "ListItem",
                "position": 2,
                "name": category,
                "item": f"{SITE_URL}/{cat_slug}/"
            },
            {
                "@type": "ListItem",
                "position": 3,
                "name": title,
                "item": url
            }
        ]
    }
    graph.append(breadcrumb)

    # 3. FAQPage Schema (Key catalyst for ChatGPT Search & Perplexity citation snippets)
    faqs = extract_faqs_from_html(content_html)
    if faqs:
        faq_entities = [
            {
                "@type": "Question",
                "name": item["question"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": item["answer"]
                }
            }
            for item in faqs
        ]
        faq_schema = {
            "@type": "FAQPage",
            "@id": f"{url}#faq",
            "mainEntity": faq_entities
        }
        graph.append(faq_schema)

    # 4. FinancialProduct / Investment Schema (IPOs and Equities)
    ipo_metrics = extract_ipo_metrics_from_html(content_html)
    if ipo_data:
        ipo_metrics.update(ipo_data)

    is_ipo = "ipo" in title.lower() or "ipo" in category.lower() or "drhp" in content_html.lower() or "rhp" in content_html.lower()

    if entity or ticker or is_ipo:
        prod_name = entity or (title.split("IPO")[0].strip() + " IPO" if "IPO" in title else title[:60])
        fin_product = {
            "@type": "FinancialProduct",
            "@id": f"{url}#financial-asset",
            "name": prod_name,
            "description": f"Audited primary and secondary equity market data for {prod_name} on IPO Bulletin.",
            "currency": "INR",
            "category": "Initial Public Offering (IPO)" if is_ipo else "Equities / Primary Capital Markets",
            "provider": {
                "@type": "Organization",
                "name": SITE_NAME,
                "url": SITE_URL
            }
        }
        if ticker:
            fin_product["tickerSymbol"] = f"NSE:{ticker}" if not ticker.endswith(".NS") else ticker
            fin_product["exchange"] = "National Stock Exchange of India (NSE)"
        else:
            fin_product["exchange"] = "BSE & NSE India"

        if "priceRange" in ipo_metrics:
            fin_product["offers"] = {
                "@type": "Offer",
                "priceCurrency": "INR",
                "price": ipo_metrics.get("maxPrice") or ipo_metrics.get("minPrice"),
                "priceSpecification": {
                    "@type": "PriceSpecification",
                    "priceCurrency": "INR",
                    "minPrice": ipo_metrics.get("minPrice"),
                    "maxPrice": ipo_metrics.get("maxPrice")
                }
            }
        if "issueSize" in ipo_metrics:
            fin_product["issueSize"] = ipo_metrics["issueSize"]
        if "lotSize" in ipo_metrics:
            fin_product["lotSize"] = ipo_metrics["lotSize"]
        if "openingDate" in ipo_metrics:
            fin_product["openingDate"] = ipo_metrics["openingDate"]
        if "closingDate" in ipo_metrics:
            fin_product["closingDate"] = ipo_metrics["closingDate"]
        if "listingDate" in ipo_metrics:
            fin_product["listingDate"] = ipo_metrics["listingDate"]
        if "retailMin" in ipo_metrics:
            fin_product["feesAndCommissionsSpecification"] = f"Minimum retail bid: {ipo_metrics['retailMin']}"

        graph.append(fin_product)

    # 5. Neil Patel Element 3: Original Data & Comparison Table Schema (`Dataset` — 82% AI Citation Format)
    try:
        if extract_structured_datasets is not None:
            datasets = extract_structured_datasets(content_html=content_html, title=title, url=url, entity=entity)
            if datasets:
                graph.extend(datasets)
    except Exception:
        pass

    schema_wrapper = {
        "@context": "https://schema.org",
        "@graph": graph
    }

    return f'<script type="application/ld+json">\n{json.dumps(schema_wrapper, indent=2, ensure_ascii=False)}\n</script>'

def inject_schema_into_html(
    content_html: str,
    title: str,
    url: str,
    excerpt: str,
    category: str = "IPO News & Analysis",
    image_url: Optional[str] = None,
    ticker: Optional[str] = None,
    entity: Optional[str] = None,
    ipo_data: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Appends the Schema.org JSON-LD script tag directly into the article content.
    Ensures crawler and AI engines ingest structured data even if theme hooks fail.
    """
    if 'application/ld+json' in content_html:
        return content_html  # Already present

    schema_tag = build_schema_jsonld(
        title=title,
        url=url,
        excerpt=excerpt,
        content_html=content_html,
        category=category,
        image_url=image_url,
        ticker=ticker,
        entity=entity,
        ipo_data=ipo_data,
    )
    return content_html + "\n\n" + schema_tag

if __name__ == "__main__":
    sample_html = """
    <p><strong>MUMBAI</strong> — Analysis of Tata Capital IPO.</p>
    <h3>What is the Tata Capital IPO issue size?</h3>
    <p>The total issue size is estimated at approximately ₹15,000 Crore, making it one of India's largest NBFC public offers.</p>
    <h3>When is the listing expected?</h3>
    <p>Listing is targeted on BSE and NSE under SEBI upper-layer NBFC guidelines.</p>
    """
    tag = build_schema_jsonld(
        title="Tata Capital IPO: Valuation & Metrics",
        url="https://ipobulletin.com/ipo-news-analysis/tata-capital-ipo/",
        excerpt="Tata Capital IPO analysis with issue size and valuations.",
        content_html=sample_html,
        category="IPO News & Analysis",
        entity="Tata Capital",
        ticker="TATACAP"
    )
    print("Generated Schema Tag:")
    print(tag[:500] + "\n...")
