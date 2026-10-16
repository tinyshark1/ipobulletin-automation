import datetime as dt, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import quality.prepublish_gate as G
import tempfile
_temp_dir = tempfile.TemporaryDirectory()
G.DATA_DIR = Path(_temp_dir.name)
G.LOG_FILE = Path(_temp_dir.name) / "qlog.jsonl"
IST = G.IST
NOW = dt.datetime(2026, 9, 27, 10, 0, tzinfo=IST)
BODY = " ".join(["The company plans to use the issue proceeds for capacity expansion and working capital needs."] * 40)
ART = f'''<div class="byline"><span>By Team</span></div>
<div style="x"><span style="c">✓ Fact Checked &amp; Verified</span> • Corroborated across 7 primary institutional sources: <strong>BSE, NSE</strong>.</div>
<div class="ipo-editorial-review-badge"><strong>Editorial Integrity &amp; Fact-Verification:</strong> Cross-verified. Reviewed by X.</div>
<p><strong>MUMBAI, SEPTEMBER 26, 2026</strong> — SRIT India IPO opens on September 28, 2026 with a price band of ₹123–₹130 per share and a lot size of 115 shares.</p>
<p>{BODY}</p>
<h2>Peer Comparison &amp; Valuation Context</h2>
<p>Evaluating valuation requires analyzing peers:</p>
<div class="table-responsive-wrapper"><table><tr><th>Company</th><th>P/E</th></tr><tr><td>SRIT (This IPO)</td><td>Pending verification</td></tr><tr><td>Sector Peer A</td><td>Pending verification</td></tr></table></div>
<p>Peer valuation data sourced from Screener.in and Trendlyne.</p>
<h2>Key Dates</h2><table><tr><td>Open</td><td>28 Sep</td></tr></table>
<div class="investment-verdict-box"><p>Analyst Investment Verdict</p><p><strong>Suitable For:</strong> Everyone.</p><p><strong>Risk Level:</strong> High</p></div>
<div><h3>Investment Verdict</h3><p><strong>Suitable For:</strong> Long-term</p></div>
<h2>Frequently Asked Questions</h2><h3>Should investors apply for SRIT India IPO shares based on valuations?</h3><p>Investors should review the RHP.</p>
<div><strong>SEBI Compliance</strong><p>This is not investment advice.</p></div>
<p>Sources cross-checked for this article: BSE.</p>'''
IPOS = [{"ipo_name": "SRIT India Limited", "price_band_low": 123, "price_band_high": 130, "lot_size": 115, "open_date": "2026-09-28", "close_date": "2026-09-30"}]

def test_clean_article_publishes():
    r = G.review_article("SRIT India IPO opens: price band and GMP", ART, item={"published": "2026-09-27T08:00:00+05:30"}, now=NOW, ipos=IPOS, recent_titles=[])
    assert r.status == "publish", r.summary()
    for bad in ["Verdict", "Suitable For", "Fact Checked", "Editorial Integrity", "Peer A", "Pending verification", "Should investors apply", "cross-checked"]:
        assert bad not in r.html, bad
    assert "Key Dates" in r.html and "Frequently Asked Questions" in r.html and "not investment advice" in r.html
    assert "What should investors check before applying for SRIT India IPO" in r.html
    assert len(r.fixes) >= 4

def test_wrong_price_band_goes_to_draft():
    bad = ART.replace("₹123–₹130", "₹113–₹120")
    r = G.review_article("SRIT India IPO opens", bad, item={}, now=NOW, ipos=IPOS, recent_titles=[])
    assert r.status == "draft" and any("price band" in i for i in r.issues), r.summary()

def test_wrong_lot_size_goes_to_draft():
    r = G.review_article("SRIT India IPO opens", ART.replace("115 shares", "150 shares"), now=NOW, ipos=IPOS, recent_titles=[])
    assert any("lot size" in i for i in r.issues), r.summary()

def test_wrong_open_date():
    r = G.review_article("SRIT India IPO opens", ART.replace("opens on September 28, 2026", "opens on September 29, 2026"), now=NOW, ipos=IPOS, recent_titles=[])
    assert any("open date" in i for i in r.issues), r.summary()

def test_stale_source_goes_to_draft():
    r = G.review_article("SRIT India IPO opens", ART, item={"published": "Mon, 21 Sep 2026 08:00:00 +0530"}, now=NOW, ipos=IPOS, recent_titles=[])
    assert r.status == "draft" and any("hours old" in i for i in r.issues), r.summary()

def test_old_dateline():
    r = G.review_article("SRIT India IPO opens", ART.replace("SEPTEMBER 26, 2026", "SEPTEMBER 12, 2026"), now=NOW, ipos=IPOS, recent_titles=[])
    assert any("dateline" in i for i in r.issues), r.summary()

def test_advice_language():
    r = G.review_article("SRIT India IPO opens", ART.replace("Investors should review the RHP.", "We recommend investors subscribe. Guaranteed returns!"), now=NOW, ipos=IPOS, recent_titles=[])
    assert r.status == "draft" and any("advice" in i for i in r.issues), r.summary()

def test_duplicate_blocked():
    r = G.review_article("SRIT India IPO opens: price band and GMP", ART, now=NOW, ipos=IPOS, recent_titles=["SRIT India IPO Opens - Price Band and GMP"])
    assert r.status == "reject", r.summary()

def test_missing_disclaimer():
    r = G.review_article("SRIT India IPO opens", ART.replace("This is not investment advice.", "Thanks."), now=NOW, ipos=IPOS, recent_titles=[])
    assert any("disclaimer" in i for i in r.issues), r.summary()

def test_unrelated_ipo_not_fact_checked():
    r = G.review_article("Acevector IPO GMP", ART.replace("SRIT India", "Acevector"), now=NOW, ipos=IPOS, recent_titles=[])
    assert not any("database" in i for i in r.issues), r.summary()

def test_gate_off():
    import os
    os.environ["QUALITY_GATE"] = "off"
    try:
        assert G.review_article("t", "<p>x</p>").status == "publish"
    finally:
        os.environ.pop("QUALITY_GATE")
