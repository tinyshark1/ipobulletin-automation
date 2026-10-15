"""Unit tests for the Neil Patel 8-Element SEO, GEO & AI Visibility Suite."""

import json
import os

from content.article_generator import build_system_instruction, load_neilpatel_elements_guide
from seo.ai_schema_builder import build_schema_jsonld
from seo.neilpatel_elements import (
    apply_neilpatel_elements,
    audit_conversational_headings,
    build_pillar_spoke_links,
    ensure_direct_answer_passage,
    ensure_key_takeaways_box,
    extract_defined_terms,
    extract_primary_citations,
    extract_structured_datasets,
    score_neilpatel_elements,
)


SAMPLE_ARTICLE_HTML = """
<p style="text-align: left;"><strong>MUMBAI, OCTOBER 11, 2026</strong> — Hexaware Technologies Limited (Mainboard) has filed its Red Herring Prospectus (RHP) with SEBI for a ₹8,750 Crore Initial Public Offering (IPO), scheduled to open for subscription on October 15, 2026 across BSE and NSE.</p>
<h2>Hexaware Technologies IPO: Confirmed Schedule &amp; Key Dates</h2>
<p style="text-align: left;">According to the official RHP filing on <a href="https://www.sebi.gov.in/">SEBI</a> and bidding notices on <a href="https://www.nseindia.com/">NSE India</a>, the Offer for Sale (OFS) and Fresh Issue schedule is structured as follows, with T+3 listing settlement and ASBA blocking:</p>
<table>
  <thead>
    <tr><th>Milestone</th><th>Confirmed Date</th></tr>
  </thead>
  <tbody>
    <tr><td>Bidding Opens</td><td>October 15, 2026</td></tr>
    <tr><td>Bidding Closes</td><td>October 17, 2026</td></tr>
    <tr><td>Basis of Allotment</td><td>October 20, 2026</td></tr>
    <tr><td>Listing on BSE &amp; NSE</td><td>October 22, 2026</td></tr>
  </tbody>
</table>
<h2>Issue Structure, Price Band &amp; Lot Economics</h2>
<p style="text-align: left;">Primary market data tracked by Chittorgarh and IPOWatch alongside fundamental metrics on Screener.in show the QIB, sNII, and bNII reservation quotas and Return on Net Worth (RoNW) benchmarks. Investors can also review our <a href="https://ipobulletin.com/ipo-calendar/">live IPO calendar and bidding schedule</a> and <a href="https://ipobulletin.com/open-ipos/">open and upcoming IPO calendar</a>.</p>
<table>
  <thead>
    <tr><th>Parameter</th><th>Verified Detail</th></tr>
  </thead>
  <tbody>
    <tr><td>Price Band</td><td>₹674 – ₹708 per share</td></tr>
    <tr><td>Total Issue Size</td><td>₹8,750 Crore</td></tr>
    <tr><td>Minimum Lot Size</td><td>21 Shares</td></tr>
    <tr><td>Minimum Retail Investment</td><td>₹14,868 (21 Shares)</td></tr>
  </tbody>
</table>
<h2>Frequently Asked Questions</h2>
<h3>What should investors check before applying for the Hexaware Technologies IPO?</h3>
<p>Investors should review the post-issue P/E valuation relative to listed IT services peers, the Offer for Sale (OFS) share in the RHP, and three-year operating cash flows.</p>
<h3>What is the lot size and minimum investment for the Hexaware Technologies IPO?</h3>
<p>The minimum lot size is 21 equity shares, requiring a minimum retail investment of ₹14,868 at the upper price band of ₹708 per share.</p>
<h3>Where will Hexaware Technologies shares list and how can applicants check allotment status?</h3>
<p>The equity shares will list on BSE and NSE under the T+3 timeline, and applicants can verify allotment on the registrar portal or BSE/NSE allotment pages.</p>
"""


def test_skill_files_exist_and_load_into_system_instruction():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill_dir = os.path.join(root, "skills", "neilpatel-seo-ai-visibility")
    assert os.path.isfile(os.path.join(skill_dir, "SKILL.md"))
    assert os.path.isfile(os.path.join(skill_dir, "elements_guide.md"))
    assert os.path.isfile(os.path.join(skill_dir, "ai_visibility_checklist.md"))

    guide = load_neilpatel_elements_guide()
    assert "Element 1: Executive Key Takeaways Box" in guide
    assert "Element 8: High-CTR Entity-First Headlines" in guide

    sys_inst = build_system_instruction()
    assert "NEIL PATEL SEO, GEO & AI VISIBILITY 8-ELEMENT PLAYBOOK" in sys_inst
    assert "ipo-key-takeaways" in sys_inst


def test_element_1_and_2_direct_answer_and_key_takeaways_injection():
    enriched = ensure_direct_answer_passage(SAMPLE_ARTICLE_HTML)
    assert 'class="ipo-direct-answer"' in enriched

    with_box = ensure_key_takeaways_box(enriched, title="Hexaware Technologies IPO: Price Band & Dates", entity="Hexaware Technologies")
    assert 'class="ipo-key-takeaways"' in with_box
    assert "Key Takeaways at a Glance" in with_box
    assert "October 15, 2026" in with_box

    # Idempotency check: calling again should not duplicate the box
    again = ensure_key_takeaways_box(with_box, title="Hexaware Technologies IPO: Price Band & Dates", entity="Hexaware Technologies")
    assert again.count('class="ipo-key-takeaways"') == 1


def test_element_3_structured_datasets_extraction():
    datasets = extract_structured_datasets(
        SAMPLE_ARTICLE_HTML,
        title="Hexaware Technologies IPO: Price Band ₹674–₹708 & Dates",
        url="https://ipobulletin.com/ipo-news-analysis/hexaware-technologies-ipo/",
        entity="Hexaware Technologies",
    )
    assert len(datasets) == 2
    assert datasets[0]["@type"] == "Dataset"
    assert "Confirmed Schedule" in datasets[0]["name"]
    assert "Bidding Opens" in datasets[0]["variableMeasured"]
    assert datasets[1]["@type"] == "Dataset"
    assert "Price Band" in datasets[1]["variableMeasured"]


def test_element_4_5_6_7_extractions():
    headings = audit_conversational_headings(SAMPLE_ARTICLE_HTML)
    assert headings["passed"] is True
    assert len(headings["question_headings"]) == 3

    citations = extract_primary_citations(SAMPLE_ARTICLE_HTML)
    assert any("sebi.gov.in" in u for u in citations["citations"])
    assert any("nseindia.com" in u for u in citations["citations"])
    mention_names = [m["name"] for m in citations["mentions"]]
    assert "Chittorgarh" in mention_names
    assert "IPOWatch" in mention_names

    terms = extract_defined_terms(SAMPLE_ARTICLE_HTML)
    term_codes = [t["termCode"] for t in terms]
    assert "RHP" in term_codes
    assert "OFS" in term_codes
    assert "ASBA" in term_codes

    links = build_pillar_spoke_links(entity="Hexaware Technologies", category="IPO News & Analysis", title="Hexaware IPO")
    urls = [l["url"] for l in links]
    assert "https://ipobulletin.com/ipo-calendar/" in urls
    assert "https://ipobulletin.com/open-ipos/" in urls
    assert "https://ipobulletin.com/check-allotment/" in urls


def test_element_8_full_post_processor_and_100_point_score():
    enriched = apply_neilpatel_elements(
        SAMPLE_ARTICLE_HTML,
        title="Hexaware Technologies IPO: Price Band ₹674–₹708, Issue Size & Key Dates",
        entity="Hexaware Technologies",
        category="IPO News & Analysis",
    )
    report = score_neilpatel_elements(
        title="Hexaware Technologies IPO: Price Band ₹674–₹708, Issue Size & Key Dates",
        excerpt="Hexaware Technologies ₹8,750 Crore mainboard IPO opens October 15, 2026 with a price band of ₹674–₹708 per share and 21-share lot size on BSE and NSE.",
        content_html=enriched,
        entity="Hexaware Technologies",
    )
    assert report["score"] == 100
    assert report["passed_elements"] == 8
    assert report["recommendations"] == []


def test_ai_schema_builder_includes_citations_mentions_about_and_datasets():
    enriched = apply_neilpatel_elements(
        SAMPLE_ARTICLE_HTML,
        title="Hexaware Technologies IPO: Price Band ₹674–₹708, Issue Size & Key Dates",
        entity="Hexaware Technologies",
    )
    schema_tag = build_schema_jsonld(
        title="Hexaware Technologies IPO: Price Band ₹674–₹708, Issue Size & Key Dates",
        url="https://ipobulletin.com/ipo-news-analysis/hexaware-technologies-ipo/",
        excerpt="Hexaware Technologies ₹8,750 Crore mainboard IPO opens October 15, 2026.",
        content_html=enriched,
        category="IPO News & Analysis",
        entity="Hexaware Technologies",
    )
    raw_json = schema_tag.replace('<script type="application/ld+json">', "").replace("</script>", "").strip()
    parsed = json.loads(raw_json)
    graph = parsed["@graph"]
    types = [node["@type"] for node in graph]

    assert "NewsArticle" in types
    assert "BreadcrumbList" in types
    assert "FAQPage" in types
    assert "FinancialProduct" in types
    assert "Dataset" in types

    news_node = next(n for n in graph if n["@type"] == "NewsArticle")
    assert ".ipo-key-takeaways" in news_node["speakable"]["cssSelector"]
    assert len(news_node.get("citation", [])) >= 2
    assert len(news_node.get("mentions", [])) >= 2
    assert any(item.get("@type") == "DefinedTerm" for item in news_node.get("about", []))


def test_optimize_post_title_and_excerpt_and_site_keywords():
    from seo.neilpatel_elements import optimize_post_title_and_excerpt
    from research.ipo_calendar_updater import _SITE_TAGLINE_SLOGAN, build_about_us_html

    assert "Live IPO GMP Today" in _SITE_TAGLINE_SLOGAN
    assert "Mainboard & SME IPO Calendar" in _SITE_TAGLINE_SLOGAN
    assert len(_SITE_TAGLINE_SLOGAN) <= 110

    about_html = build_about_us_html()
    assert "IPO GMP Today" in about_html
    assert "Link Intime" in about_html
    assert "[ipob_contact_form]" in about_html

    t1, ex1 = optimize_post_title_and_excerpt(
        title="Bonfiglioli Transmissions IPO: OFS Structure, Business Model & Market Entry",
        excerpt="Bonfiglioli Transmissions files for IPO.",
        content_html=SAMPLE_ARTICLE_HTML,
        entity="Bonfiglioli Transmissions",
        category="IPO News & Analysis",
    )
    assert "Market Entry" not in t1
    assert any(k in t1.lower() for k in ("dates", "price band", "gmp"))
    assert len(ex1) >= 80


def test_brand_authority_and_sitelinks_schema():
    from seo.ai_schema_builder import (
        build_brand_authority_jsonld_tag,
        build_brand_authority_schema,
    )

    schema = build_brand_authority_schema()
    graph = schema["@graph"]
    assert len(graph) == 3

    org_node = graph[0]
    assert "NewsMediaOrganization" in org_node["@type"]
    assert org_node["name"] == "IPO Bulletin"
    for alt in ("IPOBulletin", "ipobulletin.com", "IPO Bulletin India"):
        assert alt in org_node["alternateName"]
    assert len(org_node["contactPoint"]) == 4

    web_node = graph[1]
    assert web_node["@type"] == "WebSite"
    assert "ipobulletin.com" in web_node["alternateName"]
    assert "potentialAction" not in web_node  # SearchAction removed (Google 2024 sitelinks search deprecation)
    assert len(web_node["hasPart"]) == 6

    sitelinks_node = graph[2]
    assert sitelinks_node["@type"] == "ItemList"
    items = sitelinks_node["itemListElement"]
    assert len(items) == 6
    assert all(item["@type"] == "SiteNavigationElement" for item in items)
    sitelink_urls = [item["url"] for item in items]
    assert "https://ipobulletin.com/ipo-calendar/" in sitelink_urls
    assert "https://ipobulletin.com/open-ipos/" in sitelink_urls
    assert "https://ipobulletin.com/gmp-updates/" in sitelink_urls
    assert "https://ipobulletin.com/check-allotment/" in sitelink_urls

    tag = build_brand_authority_jsonld_tag()
    assert 'id="ipob-brand-authority-schema"' in tag
    assert "SiteNavigationElement" in tag


def test_title_optimizer_prevents_truncation_and_protects_guides():
    import re
    from seo.neilpatel_elements import optimize_post_title_and_excerpt
    from quality.publish_rules import validate_title

    # 1. Paras Healthcare: Ensure ₹1,450 Cr is never truncated to ₹1,
    t_paras, _ = optimize_post_title_and_excerpt(
        title="Paras Healthcare IPO: ₹1,450 Cr Issue Size, Dates & DRHP Details",
        excerpt="Paras Healthcare files DRHP for ₹1,450 crore IPO.",
        content_html="<p>Paras Healthcare has filed DRHP with SEBI for ₹1,450 crore issue size on June 5, 2026.</p>",
        entity="Paras Healthcare",
        category="IPO News & Analysis",
    )
    assert "₹1, Issue Size" not in t_paras
    assert not re.search(r"₹\s*\d+\s*,\s*(?!\d)", t_paras)
    assert "₹1,450" in t_paras
    ok_paras, errs_paras = validate_title(t_paras, category="IPO News & Analysis", entity="Paras Healthcare")
    assert ok_paras, f"Paras title should be valid: {errs_paras}"

    # 2. ASBA Process: Evergreen guide should NOT get IPO listing suffix
    t_asba, _ = optimize_post_title_and_excerpt(
        title="ASBA Process: How Banks Block IPO Funds & Application Guide",
        excerpt="Understanding how ASBA blocks funds during an IPO application.",
        content_html="<p>ASBA ensures money remains in your bank account until allotment.</p>",
        entity="ASBA Process",
        category="IPO Guides",
    )
    assert "Issue Size, Dates & DRHP Details" not in t_asba
    assert "Price Band, Dates" not in t_asba
    assert t_asba == "ASBA Process: How Banks Block IPO Funds & Application Guide"
    ok_asba, errs_asba = validate_title(t_asba, category="IPO Guides", entity="ASBA Process")
    assert ok_asba, f"ASBA title should be valid: {errs_asba}"

    # 3. Grey Market Premium: Explainer should NOT get IPO listing suffix
    t_gmp, _ = optimize_post_title_and_excerpt(
        title="Grey Market Premium: Understanding Kostak & Subject to Sauda Mechanics",
        excerpt="Explaining Kostak rates and Subject to Sauda in unofficial grey markets.",
        content_html="<p>Grey market premium operates outside exchange regulation.</p>",
        entity="Grey Market Premium Mechanics",
        category="IPO Guides",
    )
    assert "Issue Size, Dates" not in t_gmp
    assert t_gmp == "Grey Market Premium: Understanding Kostak & Subject to Sauda Mechanics"
    ok_gmp, errs_gmp = validate_title(t_gmp, category="IPO Guides", entity="Grey Market Premium Mechanics")
    assert ok_gmp, f"GMP title should be valid: {errs_gmp}"

    # 4. Multi-company stock headline: Should NOT prepend Share Price & News
    t_stock, _ = optimize_post_title_and_excerpt(
        title="Adani Power & Bajaj Holdings: Technical Momentum Drives Analyst Focus",
        excerpt="Adani Power and Bajaj Holdings show momentum in market session.",
        content_html="<p>Both companies experienced high volume trading.</p>",
        entity="Adani Power",
        category="Market Analysis",
    )
    assert not t_stock.startswith("Adani Power & Bajaj Holdings Share Price & News:")
    assert t_stock == "Adani Power & Bajaj Holdings: Technical Momentum Drives Analyst Focus"
    ok_stock, errs_stock = validate_title(t_stock, category="Market Analysis", entity="Adani Power")
    assert ok_stock, f"Stock title should be valid: {errs_stock}"


def test_validate_title_catches_all_defect_classes():
    from quality.publish_rules import validate_title

    # Dangling currency / truncation
    bad_t1 = "Paras Healthcare IPO: ₹1, Issue Size, Dates & DRHP Details"
    ok1, reasons1 = validate_title(bad_t1, category="IPO News & Analysis", entity="Paras Healthcare")
    assert not ok1
    assert any("dangling currency" in r for r in reasons1)

    # Empty placeholder
    bad_t2 = "Upcoming IPO: [Company Name] Files DRHP"
    ok2, reasons2 = validate_title(bad_t2, category="IPO News & Analysis", entity="")
    assert not ok2
    assert any("placeholder" in r for r in reasons2)

    # Generic suffix on educational guide
    bad_t3 = "ASBA Process: How Banks Block IPO Funds, Issue Size, Dates & DRHP Details"
    ok3, reasons3 = validate_title(bad_t3, category="IPO Guides", entity="ASBA Process")
    assert not ok3
    assert any("generic IPO/stock listing suffix" in r for r in reasons3)

    # Multi-company Share Price & News
    bad_t4 = "Adani Power & Bajaj Holdings Share Price & News: Technical Momentum"
    ok4, reasons4 = validate_title(bad_t4, category="Market Analysis", entity="Adani Power")
    assert not ok4
    assert any("Share Price & News" in r for r in reasons4)



