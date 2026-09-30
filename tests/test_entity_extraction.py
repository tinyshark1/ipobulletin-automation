import sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
import research.entity_nlp as NLP
import research.verifier as V

ROOT = Path(__file__).resolve().parent.parent


def _spacy_ready() -> bool:
    try:
        import spacy
        spacy.load(NLP.MODEL)
        return True
    except Exception:
        return False


needs_spacy = pytest.mark.skipif(not _spacy_ready(), reason="spaCy model en_core_web_sm not installed")

# Real headlines from data/published.db that the regex rules could not resolve
# (run_pipeline logged "Could not extract valid company entity from title").
REAL_FIXED = [
    ("Why Bosch Home Comfort Shares Are Surging: AC Price Hikes & 91% Rebound", "Bosch Home Comfort"),
    ("Why NTPC Green Energy Shares Are Surging: Fifth Straight Gain & Outlook", "NTPC Green Energy"),
    ("Why Larsen & Toubro Shares Are Surging: Margin Triggers & Valuation Impact", "Larsen & Toubro"),
    ("Why State Bank of India Shares Are Surging: Capex Triggers & Financial Impact", "State Bank of India"),
    ("Why Sterling and Wilson Shares Are Surging: ₹985 Cr Orders & Financial Impact", "Sterling and Wilson"),
    ("Why Engineers India Shares Are Surging: Small-Cap Rallies & Momentum", "Engineers India"),
    ("Why RHI Magnesita India Shares Are Surging: Volume Spike & Long-Term Financial Impact", "RHI Magnesita India"),
    ("Why United Spirits Shares Are Surging: Third Consecutive Session Gain", "United Spirits"),
    ("Why Anlon Healthcare Shares Are Surging: 105% Surge & Sector Momentum", "Anlon Healthcare"),
    ("Why Skyways Air Services Shares Are Surging: Q1 Profit & Dividend Trigger", "Skyways Air Services"),
    ("Why Adani Energy Shares Are Surging 4%: Jefferies' Smart Meter Bull Case", "Adani Energy"),
    ("Why HCL Technologies Is Launching HCLTech Pulse: Financial Impact & Strategy", "HCL Technologies"),
    ("Why Prestige Group Dropped Its Rs 2,700 Cr IPO: Market Impact & Strategy", "Prestige Group"),
    ("Vikram Solar: 400 MW EPC Order Triggers 3% Rally in Clean Energy Shares", "Vikram Solar"),
    ("Axiscades Technologies: Block Deal Triggers 10% Upper Circuit & Defence Rally", "Axiscades Technologies"),
    ("Lenskart Block Deal: Platinum Jasmine Offloads Stake & Stock Drops 3%", "Lenskart"),
    ("Orissa Minerals Development Company Q1 Results: Net Profit Touches ₹3.45 Crore on 47.91% Revenue Surge",
     "Orissa Minerals Development Company"),
    ("Motilal Oswal Financial Services Credit Upgrade: Balance Sheet Impact", "Motilal Oswal Financial Services"),
    ("National Stock Exchange Anchor Allocation: $703 Million Secured in Mega IPO", "National Stock Exchange"),
    ("Market Movers Today: Bharat Dynamics, NTPC & Waaree Energies Shares in Focus", "Bharat Dynamics"),
    ("Buzzing Stocks: Coal India, Godfrey Phillips, BEL, Tata Chemicals fall 3-5% after Q1 earnings", "Coal India"),
    ("Market Trading Guide: PVR Inox, Radico Khaitan among 5 stock recommendations for Thursday", "PVR Inox"),
    ("Why it’s getting harder for Tata Sons to resist an IPO", "Tata Sons"),
    ("CleanMax Green Bond Issue & Nuvoco Deal: Balance Sheet & Valuation Analysis", "CleanMax"),
]

# Real headlines the regex rules already handled: results must not change.
REAL_UNCHANGED = [
    ("Nityas Gems & Jewellery IPO: Key Details, Market Sentiment & Initial Subscription", "Nityas Gems & Jewellery"),
    ("Roongta Entertainment IPO: DRHP Filed for NSE SME Listing, Fresh Issue Details", "Roongta Entertainment"),
    ("Paramount Syntex IPO Opens for Bidding: Issue Structure, Retail Quota & Financial Track Record", "Paramount Syntex"),
    ("GIFT Nifty Pre-Market Analysis: Cautious Sensex Open & Asian Rebound Cues", "GIFT Nifty"),
    ("Swastika Infra Debuts: Listing Day Analysis & Post-Listing Outlook", "Swastika Infra"),
    ("S.K.Offset IPO: Valuation Analysis, Sector Peer Benchmarks & GMP Tracking", "S.K.Offset"),
    ("Inox Clean Energy IPO: ₹10,000 Cr Filing, Valuation Analysis & Motilal Backing", "Inox Clean Energy"),
    ("AssetGro Fintech Files Pre-Filed IPO: Valuation & Strategy Insights", "AssetGro Fintech"),
    ("Rupee Plummets Past 96: RBI Defense Strategies and Macroeconomic Fallout", "RBI"),
    ("Why Nifty 50 Is Falling: September Sell-Off Trigger & Support Levels", "Nifty 50"),
]

# Real headlines that are not about one company: must stay empty.
REAL_NOT_A_COMPANY = [
    "US Markets: Nasdaq Hits Record High on Tech Rally & Oil Price Dip",
    "Why Yen Is Falling After BOJ Rate Hike: Global Market Impact & Long-Term Outlook",
    "Why These 12 Midcap Stocks Are Surging: Technical Triggers & Market Impact",
    "Stock market holiday: BSE, NSE closed today for Ganesh Chaturthi",
    "India 10-Year Bond Yields: US Treasury Relief Snaps Four-Day Slide",
    "Why Dow and S&P 500 Are Falling: Oil Surges Near $100 as Nasdaq Sets Record",
    "BSE 500 Market Valuation Analysis: Over 50% Stocks Trade Below 5-Year Average P/E",
]


@pytest.fixture
def no_spacy(monkeypatch):
    NLP._nlp.cache_clear()
    monkeypatch.setenv("ENTITY_SPACY", "off")
    yield
    NLP._nlp.cache_clear()


def test_examples_are_real_headlines():
    db = ROOT / "data" / "published.db"
    if not db.exists():
        pytest.skip("published.db not present")
    titles = {r[0] for r in sqlite3.connect(str(db)).execute("select title from published_articles")}
    for t, _ in REAL_FIXED + REAL_UNCHANGED:
        assert t in titles, t
    assert len(REAL_FIXED) >= 15


@pytest.mark.parametrize("title,_", REAL_FIXED)
def test_regex_alone_fails_on_these(title, _):
    assert V._extract_entity_regex(title) == ""


@needs_spacy
@pytest.mark.parametrize("title,expected", REAL_FIXED)
def test_spacy_fallback_extracts_company(title, expected):
    assert V.extract_entity_name(title) == expected


@pytest.mark.parametrize("title,expected", REAL_UNCHANGED)
def test_titles_that_already_worked_are_unchanged(title, expected):
    assert V._extract_entity_regex(title) == expected
    assert V.extract_entity_name(title) == expected


@needs_spacy
@pytest.mark.parametrize("title", REAL_NOT_A_COMPANY)
def test_non_company_headlines_stay_empty(title):
    assert V.extract_entity_name(title) == ""


@needs_spacy
def test_no_regression_on_any_published_title():
    db = ROOT / "data" / "published.db"
    if not db.exists():
        pytest.skip("published.db not present")
    for (t,) in sqlite3.connect(str(db)).execute("select title from published_articles"):
        regex = V._extract_entity_regex(t)
        if regex:
            assert V.extract_entity_name(t) == regex, t


def test_without_spacy_behaviour_is_the_regex(no_spacy):
    for title, _ in REAL_FIXED:
        assert V.extract_entity_name(title) == ""
    for title, expected in REAL_UNCHANGED:
        assert V.extract_entity_name(title) == expected


def test_missing_spacy_module_is_handled(monkeypatch):
    NLP._nlp.cache_clear()
    monkeypatch.setitem(sys.modules, "spacy", None)          # import spacy -> ImportError
    try:
        assert NLP.extract_entity_nlp(REAL_FIXED[0][0]) == ""
    finally:
        NLP._nlp.cache_clear()


# ---------------------------------------------------------------- rules layer
@pytest.mark.parametrize("title,subject", [
    ("Suzlon Energy Share Price Today Live Updates: Stock Rises 2%", "Suzlon Energy"),
    ("Why Bosch Home Comfort Shares Are Surging: AC Price Hikes", "Bosch Home Comfort"),
    ("Acme Solar IPO GMP Today: Grey Market Premium Rises", "Acme Solar"),
    ("Orissa Minerals Development Company Q1 Results: Net Profit", "Orissa Minerals Development Company"),
    ("Market Movers Today: Bharat Dynamics, NTPC Shares in Focus", "Bharat Dynamics, NTPC"),
    ("National Stock Exchange Anchor Allocation: $703 Million", "National Stock Exchange"),
])
def test_headline_subject(title, subject):
    assert NLP.headline_subject(title) == subject


@pytest.mark.parametrize("raw,clean", [
    ("Hero Motors Limited", "Hero Motors"), ("SS Retail Ltd.", "SS Retail"), ("Larsen & Toubro", "Larsen & Toubro"),
    ("Waaree Energies and", "Waaree Energies"), ("Tata Steel Ltd", "Tata Steel"),
])
def test_normalise(raw, clean):
    assert NLP.normalise(raw) == clean


@pytest.mark.parametrize("name,generic", [
    ("Coal India", False), ("State Bank of India", False), ("India", True), ("US Markets", True),
    ("BSE", True), ("Midcap", True), ("Japanese Yen", True), ("Tata Sons", False),
])
def test_is_generic(name, generic):
    assert NLP.is_generic(name) is generic
