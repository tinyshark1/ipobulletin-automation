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
AUTHOR_NAME = "Raj Verma"
AUTHOR_DESCRIPTION = (
    "Founder & Lead Financial Editor at IPO Bulletin. Leading an AI-assisted primary "
    "markets research desk cross-verified against 7+ institutional data sources including "
    "BSE, NSE, SEBI filings, Chittorgarh, IPOWatch, Screener, and Moneycontrol."
)

def extract_faqs_from_html(content_html: str) -> List[Dict[str, str]]:
    """
    Extracts FAQ questions and answers from article HTML.
    Supports <h3>Question?</h3> <p>Answer</p> as well as <strong>Question?</strong> Answer.
    """
    faqs = []
    # Pattern 1: <h3>Question?</h3> followed by <p>Answer</p>
    matches = re.findall(
        r'<h3[^>]*>(.*?\?.*?)</h3>\s*<p[^>]*>(.*?)</p>',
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
            "cssSelector": [".entry-title", ".ipob-post-excerpt", ".ipo-direct-answer", "h1", ".lead"]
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
            "@type": "Person",
            "name": "Raj Verma",
            "jobTitle": "Founder & Lead Financial Editor",
            "url": f"{SITE_URL}/author/raj-verma/",
            "worksFor": {
                "@type": "Organization",
                "name": SITE_NAME,
                "url": SITE_URL
            },
            "description": "Founder & Lead Financial Editor at IPO Bulletin. Leading an AI-assisted primary markets research desk cross-verified against 7+ institutional data sources including BSE, NSE, SEBI filings, Chittorgarh, IPOWatch, Screener, and Moneycontrol.",
            "hasCredential": [
                {
                    "@type": "EducationalOccupationalCredential",
                    "credentialCategory": "Editorial Standard",
                    "name": "Primary Capital Markets Research Desk & SEBI LODR Disclosure Verification"
                },
                {
                    "@type": "EducationalOccupationalCredential",
                    "credentialCategory": "Fact-Checking Standard",
                    "name": "7-Source Verification Framework (BSE, NSE, SEBI, Chittorgarh, IPOWatch, Screener, Moneycontrol)"
                }
            ]
        },
        "reviewedBy": {
            "@type": "Person",
            "name": "Raj Verma",
            "jobTitle": "Founder & Lead Financial Editor",
            "url": f"{SITE_URL}/author/raj-verma/",
            "hasCredential": {
                "@type": "EducationalOccupationalCredential",
                "credentialCategory": "Fact-Checking Standard",
                "name": "7-Source Multi-Tracker Cross-Verification Protocol"
            }
        },
        "articleSection": category,
    }

    if image_url:
        news_article["image"] = [image_url]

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
