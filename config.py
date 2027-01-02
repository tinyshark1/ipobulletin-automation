"""Configuration settings for IPO Bulletin AI content automation engine."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
ASSETS_DIR = BASE_DIR / "assets"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# WordPress Settings
WP_URL = os.getenv("WORDPRESS_URL", "https://ipobulletin.com").rstrip("/")
WP_USER = os.getenv("WORDPRESS_USERNAME", "Project2")
WP_APP_PASSWORD = os.getenv("WORDPRESS_APP_PASSWORD", "")
PUBLISH_STATUS = os.getenv("PUBLISH_STATUS", "publish")
MAX_POSTS_PER_RUN = int(os.getenv("MAX_POSTS_PER_RUN", "3"))

# AI Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Centralized Model Registry per Claude PLAN_18OCT_INTEGRATION.md
# Single source of truth for all AI models used across the pipeline
MODELS = {
    "writer": os.getenv("MODEL_WRITER", "gemini-3.8-flash"),
    "editor": os.getenv("MODEL_EDITOR", "gemini-3.8-flash"),
    "fact_check": os.getenv("MODEL_FACT_CHECK", "gemini-3.8-flash"),
    "classification": os.getenv("MODEL_CLASSIFICATION", "gemini-3.5-flash-lite"),
    "image": os.getenv("MODEL_IMAGE", "gemini-nano-banana-2.1"),
    "image_premium": os.getenv("MODEL_IMAGE_PREMIUM", "gemini-3-pro-image"),
    "flagship": os.getenv("MODEL_FLAGSHIP", "gemini-4-argon"),
    "tts": os.getenv("MODEL_TTS", "en-IN-Journey-D"),
}

# Fallback chain for text generation (strictly within Gemini 3.x series per Claude)
MODEL_FALLBACK_CHAIN = [
    MODELS["writer"],
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
]

# Content Categories mapped to WordPress category names / slugs
CATEGORIES = {
    "ipo_news": {
        "name": "IPO News & Analysis",
        "keywords": ["ipo", "public issue", "draft red herring", "drhp", "rhp", "anchor investors", "mainboard"],
    },
    "gmp_updates": {
        "name": "GMP Updates",
        "keywords": ["gmp", "grey market premium", "kostak", "subject to sauda", "listing gain"],
    },
    "market_analysis": {
        "name": "Market Analysis",
        "keywords": ["nifty", "sensex", "market rally", "indices", "fii", "dii", "bse", "nse", "dalal street"],
    },
    "listing_reviews": {
        "name": "Listing Day Reviews",
        "keywords": ["listing", "lists at", "debuts", "listing gain", "premium listing", "discount listing"],
    },
    "expert_opinions": {
        "name": "Expert Opinions",
        "keywords": ["analyst", "recommendation", "subscribe", "avoid", "brokerage", "target price", "consensus"],
    },
    "ipo_guides": {
        "name": "IPO Guides",
        "keywords": ["how to apply", "upi", "allotment status", "retail quota", "hni quota", "asba"],
    },
}

# 50-Source Intelligence Master Network
MASTER_PLATFORMS = [
    # 1. Financial News & Pre-Market Briefings
    {"name": "The Hindu / The Hindu BusinessLine", "domain": "thehindu.com", "category": "news", "role": "Legacy institutional authority, regulatory depth & precise prospectus-level reporting (Hermes benchmark standard)"},
    {"name": "Forbes India", "domain": "forbesindia.com", "category": "news", "role": "Long-form business analysis & editorial perspective"},
    {"name": "Moneycontrol", "domain": "moneycontrol.com", "category": "news", "role": "Market benchmark & pre-market setup"},
    {"name": "The Economic Times / ET Markets", "domain": "economictimes.indiatimes.com", "category": "news", "role": "Morning market briefing & FII/DII tracking"},
    {"name": "Financial Express", "domain": "financialexpress.com", "category": "news", "role": "Brokerage tips & sectoral analysis"},
    {"name": "Livemint", "domain": "livemint.com", "category": "news", "role": "Macro outlook & DRHP/RHP teardowns"},
    {"name": "Business Standard", "domain": "business-standard.com", "category": "news", "role": "Institutional strategy & Nifty pivots"},
    {"name": "CNBC-TV18", "domain": "cnbctv18.com", "category": "news", "role": "Live corporate commentary & promoter interviews"},
    {"name": "Zee Business", "domain": "zeebiz.com", "category": "news", "role": "Retail trader trigger lists & setup tips"},
    {"name": "Bloomberg Markets", "domain": "bloomberg.com", "category": "news", "role": "Gift Nifty, crude, global institutional cues"},
    {"name": "Reuters Markets", "domain": "reuters.com", "category": "news", "role": "Global macro & commodities intelligence"},
    {"name": "CNBC Global", "domain": "cnbc.com", "category": "news", "role": "US futures & international tech triggers"},
    {"name": "MarketWatch", "domain": "marketwatch.com", "category": "news", "role": "Global retail sentiment & IPO calendar"},
    {"name": "Investing.com", "domain": "in.investing.com", "category": "news", "role": "Economic calendars & technical heatmaps"},

    # 2. IPO Tracking & Grey Market (GMP)
    {"name": "Chittorgarh", "domain": "chittorgarh.com", "category": "ipo_tracker", "role": "Premier Indian tracker for Mainboard/SME IPO dates, GMP, and subscription levels"},
    {"name": "IPOWatch", "domain": "ipowatch.in", "category": "ipo_tracker", "role": "Unofficial GMP updates, issue dates & expected debut pricing"},
    {"name": "InvestorZone", "domain": "investorzone.in", "category": "ipo_tracker", "role": "SME & Mainboard reviews, unlisted share tracking"},
    {"name": "IPO Central", "domain": "ipocentral.in", "category": "ipo_tracker", "role": "Prospectus analysis, financial summaries & institutional trends"},
    {"name": "Planify", "domain": "planify.in", "category": "ipo_tracker", "role": "Unlisted equity discovery & pre-IPO valuations"},
    {"name": "UnlistedZone", "domain": "unlistedzone.com", "category": "ipo_tracker", "role": "Pre-IPO balance sheets & grey trading prices"},
    {"name": "IPO Scoop", "domain": "iposcoop.com", "category": "ipo_tracker", "role": "Expected debut pricing and historical track records"},
    {"name": "Renaissance Capital", "domain": "renaissancecapital.com", "category": "ipo_tracker", "role": "Institutional-grade international IPO intelligence"},

    # 3. Stock Research & Market Setup
    {"name": "Screener.in", "domain": "screener.in", "category": "research", "role": "Financial screens, concall transcripts & fundamental metrics"},
    {"name": "Trendlyne", "domain": "trendlyne.com", "category": "research", "role": "Broker target updates, DVM scores, FII activity"},
    {"name": "StockEdge", "domain": "stockedge.com", "category": "research", "role": "Daily institutional deliveries & technical scan setups"},
    {"name": "Tickertape", "domain": "tickertape.in", "category": "research", "role": "Daily macro scorecards & key financial ratios"},
    {"name": "Finology Ticker", "domain": "ticker.finology.in", "category": "research", "role": "IPO assessments & peer comparisons"},
    {"name": "TradingView", "domain": "tradingview.com", "category": "research", "role": "Technical breakout setups & community ideas"},
    {"name": "Chartink", "domain": "chartink.com", "category": "research", "role": "Real-time technical breakout scanners"},
    {"name": "BSE India", "domain": "bseindia.com", "category": "official", "role": "Official book-building data & regulatory filings"},
    {"name": "NSE India", "domain": "nseindia.com", "category": "official", "role": "Official pre-open order books & option chain"},

    # 4. Broker Research & Knowledge Bases
    {"name": "Zerodha Pulse", "domain": "pulse.zerodha.com", "category": "broker", "role": "Real-time institutional news aggregator"},
    {"name": "Zerodha Varsity", "domain": "zerodha.com/varsity", "category": "broker", "role": "Foundational primary market & IPO mechanics"},
    {"name": "Groww Digest", "domain": "groww.in/blog", "category": "broker", "role": "Plain-English IPO teardowns & pre-market explainers"},
    {"name": "Angel One", "domain": "angelone.in", "category": "broker", "role": "Morning setup notes, pivot tables & analyst picks"},
    {"name": "Motilal Oswal", "domain": "motilaloswal.com", "category": "broker", "role": "Institutional morning notes & IPO recommendations"},
    {"name": "ICICIdirect Research", "domain": "icicidirect.com", "category": "broker", "role": "Daily momentum picks & IPO report cards"},
    {"name": "HDFC Securities", "domain": "hdfcsec.com", "category": "broker", "role": "Morning market wrap & strategy before 9:00 AM IST"},

    # 5. Aggregators & Global Trackers
    {"name": "Google Finance", "domain": "google.com/finance", "category": "aggregator", "role": "Watchlists, pre-market futures & automated tracking"},
    {"name": "Yahoo Finance", "domain": "finance.yahoo.com", "category": "aggregator", "role": "Earnings calendars & global macro commentary"},
    {"name": "MSN Money", "domain": "msn.com/en-us/money", "category": "aggregator", "role": "Curated market tips & index futures"},
    {"name": "Finviz", "domain": "finviz.com", "category": "aggregator", "role": "Visual global market maps & sector momentum"},
    {"name": "Seeking Alpha", "domain": "seekingalpha.com", "category": "aggregator", "role": "Community equity theses & pre-market breakfast"},
    {"name": "Benzinga", "domain": "benzinga.com", "category": "aggregator", "role": "Morning catalyst watchlists & pre-market outlook"},
    {"name": "TipRanks", "domain": "tipranks.com", "category": "aggregator", "role": "Analyst consensus & target price updates"},

    # 6. Open Discussion Platforms & Forums
    {"name": "TradingQ&A by Zerodha", "domain": "tradingqna.com", "category": "forum", "role": "Daily market mechanics & IPO allocation queries"},
    {"name": "ValuePickr Forum", "domain": "forum.valuepickr.com", "category": "forum", "role": "Long-term fundamental balance-sheet threads & unlisted reviews"},
    {"name": "Reddit r/IndianStockMarket", "domain": "reddit.com/r/IndianStockMarket", "category": "forum", "role": "Retail sentiment & pre-market speculation"},
    {"name": "Reddit r/IndiaInvestments", "domain": "reddit.com/r/IndiaInvestments", "category": "forum", "role": "Macroeconomic events & rational valuation discussions"},
    {"name": "Reddit r/WallStreetBets", "domain": "reddit.com/r/wallstreetbets", "category": "forum", "role": "Global retail momentum & catalysts"},
    {"name": "StockTwits", "domain": "stocktwits.com", "category": "forum", "role": "Real-time ticker stream & trending IPO chatter"},
    {"name": "Moneycontrol Message Boards (MMB)", "domain": "mmb.moneycontrol.com", "category": "forum", "role": "High-velocity retail comment threads on upcoming IPOs"},
]

# Trusted Live RSS Feeds
RSS_SOURCES = [
    {
        "name": "Moneycontrol Top News",
        "url": "https://www.moneycontrol.com/rss/MCtopnews.xml",
        "category_hint": "ipo_news",
    },
    {
        "name": "Economic Times IPO",
        "url": "https://economictimes.indiatimes.com/markets/ipos/fpos/rssfeeds/2146842.cms",
        "category_hint": "ipo_news",
    },
    {
        "name": "Livemint Markets",
        "url": "https://www.livemint.com/rss/market",
        "category_hint": "market_analysis",
    },
    {
        "name": "IPOWatch Feed",
        "url": "https://ipowatch.in/feed/",
        "category_hint": "gmp_updates",
    },
    {
        "name": "IPO Central Feed",
        "url": "https://ipocentral.in/feed/",
        "category_hint": "ipo_news",
    },
    {
        "name": "Business Standard Markets",
        "url": "https://www.business-standard.com/rss/markets-106.rss",
        "category_hint": "market_analysis",
    },
    {
        "name": "Financial Express Markets",
        "url": "https://www.financialexpress.com/market/feed/",
        "category_hint": "market_analysis",
    },
    {
        "name": "Financial Express IPO",
        "url": "https://www.financialexpress.com/market/ipo-news/feed/",
        "category_hint": "ipo_news",
    },
    {
        "name": "Economic Times Markets Feed",
        "url": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
        "category_hint": "market_analysis",
    },
    {
        "name": "The Hindu Business & Markets",
        "url": "https://www.thehindu.com/business/markets/feeder/default.rss",
        "category_hint": "market_analysis",
    },
]

# Real-time trending, viral discussions, forum buzz, and breaking queries
GOOGLE_NEWS_QUERIES = [
    "buzzing stocks today NSE BSE Moneycontrol",
    "trending stocks Dalal street today Livemint",
    "GIFT Nifty live morning cues Dalal Street",
    "Nifty Sensex pre-market setup today Moneycontrol",
    "IPO GMP today Chittorgarh IPOWatch",
    "site:chittorgarh.com IPO GMP",
    "site:ipowatch.in IPO Grey Market Premium",
    "stocks trending social media India Dalal Street",
    "top gainers losers today NSE BSE",
    "site:economictimes.indiatimes.com IPO",
    "site:livemint.com market analysis",
    "multibagger stock news today Livemint",
    "SEBI circular breaking news regulation",
    "FII DII flow today Dalal street",
    "site:thehindu.com stock market IPO business",
    "site:reuters.com India stock market IPO",
    "site:forbesindia.com IPO stock market analysis",
]

GOOGLE_TRENDS_RSS_URL = "https://trends.google.com/trending/rss?geo=IN"


