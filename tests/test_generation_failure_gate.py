"""Unit tests for generation-failure phrase gate, AI refusal blocking, and financial relevance scoring."""
import pytest
from quality import publish_rules as R
from quality import prepublish_gate as G


def test_post_5947_exact_title_blocked():
    """Verify exact failure title from post 5947 is hard-blocked."""
    title = "IPO Bulletin: Non-Financial Topic – Article Generation Skipped"
    content = "<p>Due to the provided topic not being related to Indian IPOs or equities, article generation has been skipped.</p>"
    ok, why = R.check_generation_failure(title, content)
    assert not ok
    assert "generation-failure phrase detected" in why
    assert "Article Generation Skipped" in why or "Non-Financial Topic" in why


def test_refusal_phrases_in_body_blocked():
    """Verify various AI refusal phrases in body are hard-blocked."""
    refusal_samples = [
        ("Acme IPO Details", "<p>As an AI, I cannot generate content for this request.</p>"),
        ("Market Update", "<p>I am unable to provide analysis for the provided topic.</p>"),
        ("IPO Filing Review", "<p>Insufficient data available; article generation skipped.</p>"),
        ("Tech Sector Trends", "<p>I apologize, but this is not a financial topic.</p>"),
    ]
    for t, c in refusal_samples:
        ok, why = R.check_generation_failure(t, c)
        assert not ok, f"Expected {t} to be blocked, but passed: {why}"
        assert "generation-failure phrase detected" in why


def test_insufficient_length_blocked():
    """Verify short or truncated articles fail minimum word/character requirements."""
    title = "Tata Capital IPO GMP Today"
    short_content = "<p>Tata Capital IPO opens soon with GMP at Rs 25. Check SEBI filings on NSE and BSE.</p>"
    ok, why = R.check_generation_failure(title, short_content)
    assert not ok
    assert "insufficient length" in why


def test_low_financial_relevance_blocked():
    """Verify off-topic non-financial articles fail relevance scoring even if long."""
    title = "Best Gardening Tips for Spring 2026"
    # Long text with gardening concepts, zero financial terms
    paragraphs = [f"<p>Paragraph {i}: Gardening in spring requires proper soil moisture, natural sunlight, organic compost, and regular pruning of roses and seasonal shrubs across outdoor flower beds.</p>" for i in range(25)]
    content = "\n".join(paragraphs)
    ok, why = R.check_generation_failure(title, content)
    assert not ok
    assert "insufficient financial/IPO relevance" in why


def test_review_article_integration_blocks_post_5947():
    """Verify review_article integration rejects post 5947 title and marks status as reject."""
    title = "IPO Bulletin: Non-Financial Topic – Article Generation Skipped"
    content = "<p>Article generation skipped because the topic was deemed non-financial by the pipeline model.</p>"
    result = G.review_article(title=title, content_html=content)
    assert result.status == "reject"
    assert any("generation failure" in b for b in result.blocks)


def test_valid_article_passes_generation_failure_check():
    """Verify a legitimate IPO article passes check_generation_failure."""
    title = "Zetwerk Manufacturing IPO: Price Band ₹143–₹151, Issue Details & GMP"
    body_paras = [
        "<p>Zetwerk Manufacturing Businesses Limited has filed its Red Herring Prospectus (RHP) with SEBI for an initial public offering (IPO) seeking to raise ₹5,012.3 Crore from the primary market.</p>",
        "<p>The equity issue comprises a fresh issue of shares and an offer for sale (OFS) by promoters and early investors. The price band has been fixed between ₹143 and ₹151 per equity share of face value ₹1 each.</p>",
        "<p>The bidding window will open on the National Stock Exchange (NSE) and Bombay Stock Exchange (BSE). Minimum retail lot size is 99 shares, requiring a minimum investment of ₹14,949 at the upper price band.</p>",
        "<p>According to grey market trackers, the current grey market premium (GMP) is quoting at a premium of ₹25 over the issue price. Anchor investors were allocated shares ahead of the public issue opening.</p>",
        "<p>Qualified Institutional Buyers (QIB) have 50% reservation, Non-Institutional Investors (NII) have 15%, while retail individual investors are allocated 35% of the net issue. Subscription figures will be tracked across Day 1, Day 2, and Day 3.</p>",
        "<p>Allotment of shares will be coordinated with the registrar and refunds will be initiated promptly following the close of the issue. Listing will take place on both NSE and BSE.</p>",
        "<p>The proceeds from the fresh issue will be utilized to fund capital expenditure requirements, repayment of certain borrowings, and general corporate purposes to support long-term growth.</p>",
        "<p>Market analysts note that the company's valuation appears competitive relative to peers in the engineering and precision manufacturing segment, though execution risks and raw material volatility remain factors to watch.</p>",
        "<p>Overall, prospective bidders should review financial performance metrics, working capital cycles, debt-to-equity ratios, and order book strength before making any capital commitment during the bidding window.</p>",
        "<p>Disclaimer: This article is for informational purposes only and does not constitute financial or investment advice. Investors should consult a certified financial advisor before subscribing.</p>",
    ]
    content = "\n".join(body_paras)
    ok, why = R.check_generation_failure(title, content)
    assert ok, f"Expected valid article to pass, but failed: {why}"
