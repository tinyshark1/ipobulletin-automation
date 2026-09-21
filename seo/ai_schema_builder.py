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

def extract_faqs_from_html(content_html: str) -> List[Dict[str, str]]:
    """
    Extracts FAQ questions and answers from article HTML.
    Looks for <h3> or <strong> questions followed by answer paragraphs.
    """
    faqs = []
    # Pattern for FAQ section questions: <h3>Question?</h3> <p>Answer</p>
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

    return faqs[:5]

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
            "name": "Senior Primary Markets Analyst",
            "jobTitle": "Financial Research Analyst",
            "worksFor": {
                "@type": "Organization",
                "name": SITE_NAME,
                "url": SITE_URL
            },
            "hasCredential": {
                "@type": "EducationalOccupationalCredential",
                "credentialCategory": "Professional Certification",
                "name": "SEBI Research Analyst & Primary Capital Market Framework"
            }
        },
        "reviewedBy": {
            "@type": "Person",
            "name": "IPO Bulletin Senior Financial Desk",
            "jobTitle": "Lead Financial Editor & Compliance Officer",
            "hasCredential": {
                "@type": "EducationalOccupationalCredential",
                "credentialCategory": "Certification",
                "name": "Audited Primary Financial Disclosures & LODR Verification"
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

    # 4. FinancialProduct / Investment Schema (if IPO or listed equity)
    if entity or ticker:
        fin_product = {
            "@type": "FinancialProduct",
            "@id": f"{url}#financial-asset",
            "name": entity or ticker,
            "description": f"Audited primary and secondary equity market data for {entity or ticker} on IPO Bulletin.",
            "currency": "INR",
            "category": "Equities / Primary Capital Markets",
            "provider": {
                "@type": "Organization",
                "name": SITE_NAME,
                "url": SITE_URL
            }
        }
        if ticker:
            fin_product["tickerSymbol"] = f"NSE:{ticker}" if not ticker.endswith(".NS") else ticker
            fin_product["exchange"] = "National Stock Exchange of India (NSE)"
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
