"""Live Indian stock ticker and market data retrieval engine."""

import json
import re
import urllib.parse
import urllib.request
from typing import Optional, Dict, Any

# Extensive map of common company names & keywords to their official NSE tickers
COMMON_NSE_TICKERS: Dict[str, str] = {
    # Public Sector & Railways
    "irfc": "IRFC.NS",
    "railway finance": "IRFC.NS",
    "rvnl": "RVNL.NS",
    "railtel": "RAILTEL.NS",
    "irctc": "IRCTC.NS",
    "ircon": "IRCON.NS",
    "bel": "BEL.NS",
    "bharat electronics": "BEL.NS",
    "hal": "HAL.NS",
    "hindustan aeronautics": "HAL.NS",
    "mazagon": "MAZDOCK.NS",
    "bhel": "BHEL.NS",
    "coal india": "COALINDIA.NS",
    "nlc india": "NLCINDIA.NS",
    "nlc": "NLCINDIA.NS",
    "ntpc": "NTPC.NS",
    "ongc": "ONGC.NS",
    "power grid": "POWERGRID.NS",
    "gail": "GAIL.NS",
    "ioc": "IOC.NS",
    "bpcl": "BPCL.NS",
    "hpcl": "HINDPETRO.NS",

    # Banking & Financials
    "sbi": "SBIN.NS",
    "state bank": "SBIN.NS",
    "hdfc bank": "HDFCBANK.NS",
    "hdfc": "HDFCBANK.NS",
    "icici bank": "ICICIBANK.NS",
    "axis bank": "AXISBANK.NS",
    "kotak": "KOTAKBANK.NS",
    "pnb": "PNB.NS",
    "bank of baroda": "BANKBARODA.NS",
    "canara bank": "CANBK.NS",
    "union bank": "UNIONBANK.NS",
    "idfc first": "IDFCFIRSTB.NS",
    "federal bank": "FEDERALBNK.NS",
    "bajaj finance": "BAJFINANCE.NS",
    "bajaj finserv": "BAJAJFINSV.NS",
    "motilal oswal": "MOTILALOFS.NS",
    "motilal oswal financial": "MOTILALOFS.NS",
    "motilal": "MOTILALOFS.NS",
    "jio financial": "JIOFIN.NS",
    "zomato": "ZOMATO.NS",
    "swiggy": "SWIGGY.NS",
    "paytm": "PAYTM.NS",
    "one97": "PAYTM.NS",
    "ola electric": "OLAELEC.NS",
    "nykaa": "NYKAA.NS",
    "delhivery": "DELHIVERY.NS",
    "policybazaar": "POLICYBZR.NS",
    "pb fintech": "POLICYBZR.NS",
    "honasa": "HONASA.NS",
    "mamaearth": "HONASA.NS",

    # Steel & Metals & Mining
    "tata steel": "TATASTEEL.NS",
    "jsw steel": "JSWSTEEL.NS",
    "jindal steel": "JINDALSTEL.NS",
    "sail": "SAIL.NS",
    "hindalco": "HINDALCO.NS",
    "vedanta": "VEDL.NS",
    "hindustan zinc": "HINDZINC.NS",
    "hind zinc": "HINDZINC.NS",
    "nalco": "NATIONALUM.NS",
    "national aluminium": "NATIONALUM.NS",
    "nmdc": "NMDC.NS",

    # IT & Telecom
    "tcs": "TCS.NS",
    "tata consultancy": "TCS.NS",
    "infy": "INFY.NS",
    "infosys": "INFY.NS",
    "wipro": "WIPRO.NS",
    "hcl tech": "HCLTECH.NS",
    "tech mahindra": "TECHM.NS",
    "l&t technology": "LTTS.NS",
    "persistent": "PERSISTENT.NS",
    "coforge": "COFORGE.NS",
    "mphasis": "MPHASIS.NS",
    "bharti airtel": "BHARTIARTL.NS",
    "airtel": "BHARTIARTL.NS",
    "vodafone idea": "IDEA.NS",

    # Auto & Ancillaries
    "tata motors": "TATAMOTORS.NS",
    "maruti": "MARUTI.NS",
    "mahindra": "M&M.NS",
    "m&m": "M&M.NS",
    "hero motocorp": "HEROMOTOCO.NS",
    "bajaj auto": "BAJAJ-AUTO.NS",
    "eicher": "EICHERMOT.NS",
    "tvs motor": "TVSMOTOR.NS",
    "force motors": "FORCEMOT.NS",
    "samvardhana": "MOTHERSON.NS",
    "motherson": "MOTHERSON.NS",
    "balkrishna": "BALKRISIND.NS",
    "mrf": "MRF.NS",
    "apollo tyres": "APOLLOTYRE.NS",
    "hyundai motor india": "HYUNDAI.NS",
    "hyundai motor": "HYUNDAI.NS",
    "hyundai": "HYUNDAI.NS",

    # Pharma & Chemicals
    "sun pharma": "SUNPHARMA.NS",
    "dr reddy": "DRREDDY.NS",
    "cipla": "CIPLA.NS",
    "divi": "DIVISLAB.NS",
    "lupin": "LUPIN.NS",
    "aurobindo": "AUROPHARMA.NS",
    "wanbury": "WANBURY.NS",
    "rallis": "RALLIS.NS",
    "tata chemicals": "TATACHEM.NS",
    "deepak nitrite": "DEEPAKNTR.NS",
    "pidilite": "PIDILITIND.NS",
    "upl": "UPL.NS",
    "srf": "SRF.NS",

    # Midcaps, Smallcaps & Infrastructure
    "ems": "EMSLIMITED.NS",
    "ems limited": "EMSLIMITED.NS",
    "godfrey phillips": "GODFRYPHLP.NS",
    "rashi peripherals": "RPTECH.NS",
    "solar industries": "SOLARINDS.NS",
    "pc jeweller": "PCJEWELLER.NS",
    "pc jewellers": "PCJEWELLER.NS",
    "raymond": "RAYMOND.NS",
    "raymond lifestyle": "RAYMONDLSL.NS",
    "kalyan jewellers": "KALYANKJIL.NS",
    "kalyan jeweller": "KALYANKJIL.NS",
    "l&t": "LT.NS",
    "larsent": "LT.NS",
    "reliance": "RELIANCE.NS",
    "itc": "ITC.NS",
    "titan": "TITAN.NS",
    "asian paints": "ASIANPAINT.NS",
    "zomato": "ZOMATO.NS",
    "swiggy": "SWIGGY.NS",
    "ola electric": "OLAELEC.NS",
    "paytm": "PAYTM.NS",
    "bse": "BSE.NS",
    "tata power": "TATAPOWER.NS",
    "tata communications": "TATACOMM.NS",
    "tata elxsi": "TATAELXSI.NS",
    "tata consumer": "TATACONSUM.NS",
    "tata technologies": "TATATECH.NS",
    "tata investment": "TATAINVEST.NS",
    "adani enterprises": "ADANIENT.NS",
    "adani ports": "ADANIPORTS.NS",
    "adani green": "ADANIGREEN.NS",

    # Sectoral Indices
    "bank nifty": "^NSEBANK",
    "nifty bank": "^NSEBANK",
    "nifty it": "^CNXIT",
    "nifty auto": "^CNXAUTO",
    "nifty metal": "^CNXMETAL",
    "nifty pharma": "^CNXPHARMA",
    "nifty fmcg": "^CNXFMCG",
    "nifty energy": "^CNXENERGY",
    "nifty media": "^CNXMEDIA",
    "nifty infra": "^CNXINFRA",
    "nifty midcap": "NIFTY_MIDCAP_100.NS",
    "nifty smallcap": "NIFTY_SMLCAP_100.NS",
    "nifty": "^NSEI",
    "sensex": "^BSESN",
}

import time

BANNED_DYNAMIC_TOKENS = {
    "tata", "birla", "adani", "reliance", "bajaj", "godrej", "hindustan", "indian", "national",
    "state", "bharat", "ventures", "capital", "holdings", "enterprise", "enterprises",
    "industries", "jeweller", "jewellers", "retail", "global", "international", "finance",
    "financial", "services", "energy", "power", "tech", "technologies", "systems", "solutions",
    "corp", "corporation", "ltd", "limited", "group", "infra", "infrastructure", "pharma",
    "bank", "banking", "green", "auto", "motors", "steel", "metals", "engineering", "investments"
}

def search_indian_ticker(query: str) -> Optional[str]:
    """Dynamically queries Yahoo Finance search for Indian stock tickers with confidence validation."""
    clean_q = re.sub(r"[^\w\s]", " ", query).strip()
    clean_q = re.sub(r"\b(ltd|limited|shares|stock|share|update|falls|rallies|buzzing|news|q1|q2|q3|q4|fy\d+)\b", "", clean_q, flags=re.I).strip()
    if not clean_q or len(clean_q) < 3:
        return None

    # Ban standalone conglomerate or generic sector keywords
    if clean_q.lower() in BANNED_DYNAMIC_TOKENS:
        return None

    url = f"https://query2.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(clean_q)}&quotesCount=8&newsCount=0"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for q in data.get("quotes", []):
                sym = q.get("symbol", "")
                quote_type = q.get("quoteType", "").upper()
                short_name = (q.get("shortname") or "").lower()
                long_name = (q.get("longname") or "").lower()

                # Rule: Never return an ETF, mutual fund, or derivative when searching for equity stock
                if quote_type in ("ETF", "MUTUALFUND", "CURRENCY", "FUTURE"):
                    continue

                if sym.endswith(".NS") or sym.endswith(".BO"):
                    query_tokens = [t.lower() for t in clean_q.split() if len(t) >= 3]
                    if not query_tokens:
                        continue
                    
                    # Multi-word: ALL tokens must be present in company name/symbol (e.g. 'Tata' and 'Power')
                    if len(query_tokens) >= 2:
                        combined_name = f"{short_name} {long_name} {sym.lower()}"
                        if all(tok in combined_name for tok in query_tokens):
                            return sym
                    else:
                        # Single-word: Must be an exact ticker root or distinct word
                        tok = query_tokens[0]
                        sym_root = sym.lower().split('.')[0]
                        if sym_root == tok or tok in short_name.split():
                            return sym
    except Exception as e:
        print(f"[INFO] Dynamic ticker search skipped for '{query}': {e}")
    return None

def detect_ticker(title: str, summary: str = "") -> str:
    """Detects the PRIMARY stock ticker with confidence verification. Returns empty string if unlisted/unverified."""
    clean_title = re.sub(r"^buzzing\s*stocks?\s*:\s*", "", title, flags=re.I).strip()
    clean_lower = clean_title.lower()

    # Rule 1: Unlisted IPOs (pre-listing) NEVER have active exchange tickers!
    is_unlisted_ipo = any(k in clean_lower for k in ["ipo", "pre-ipo", "drhp", "rhp", "grey market", "gmp", "allotment", "bidding", "subscription"])
    is_listing_day = any(k in clean_lower for k in ["listing day", "debuts at", "lists at", "listed at"])
    if is_unlisted_ipo and not is_listing_day:
        return ""

    # Rule 2: Market holidays and general retrospective wraps never attach stock tickers
    if any(k in clean_lower for k in ["market holiday", "closed today", "trading holiday", "holiday:", "year-ender", "year ender", "roundup"]):
        return ""

    # Rule 3: Match against static Indian ticker dictionary, prioritizing LONGEST match first (e.g. 'tata power' before 'tata')
    sorted_keywords = sorted(COMMON_NSE_TICKERS.keys(), key=len, reverse=True)
    for keyword in sorted_keywords:
        match = re.search(rf"\b{re.escape(keyword)}\b", clean_lower)
        if match:
            return COMMON_NSE_TICKERS[keyword]

    # Rule 4: Dynamic search with multi-word candidate entity
    from research.verifier import extract_entity_name
    candidate_entity = extract_entity_name(clean_title)
    if candidate_entity and len(candidate_entity.split()) >= 2:
        dyn = search_indian_ticker(candidate_entity)
        if dyn:
            return dyn

    # Rule 5: Explicit index or sectoral commentary
    full_text = f"{title} {summary}".lower()
    if any(k in clean_lower for k in ["bank nifty", "nifty bank"]):
        return "^NSEBANK"
    elif any(k in clean_lower for k in ["nifty it", "it index"]):
        return "^CNXIT"
    elif any(k in clean_lower for k in ["nifty auto", "auto index"]):
        return "^CNXAUTO"
    elif any(k in clean_lower for k in ["nifty metal", "metal index"]):
        return "^CNXMETAL"
    elif any(k in clean_lower for k in ["nifty pharma", "pharma index"]):
        return "^CNXPHARMA"
    elif any(k in clean_lower for k in ["nifty 50", "nifty closes", "nifty ends", "nifty hits", "market wrap", "closing bell"]):
        return "^NSEI"
    elif any(k in clean_lower for k in ["sensex closes", "sensex ends", "sensex drops", "sensex rallies"]):
        return "^BSESN"

    # Default to empty string: ZERO ticker fabrication
    return ""

def fetch_live_quote(symbol: str) -> Optional[Dict[str, Any]]:
    """Fetches real-time market quote data for an Indian stock ticker."""
    ts = int(time.time())
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval=1d&range=1d&_={ts}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            meta = data.get("chart", {}).get("result", [{}])[0].get("meta", {})
            ltp = meta.get("regularMarketPrice")
            if ltp is None:
                return None

            prev_close = meta.get("previousClose") or meta.get("chartPreviousClose") or ltp
            change = ltp - prev_close
            pct_change = (change / prev_close) * 100 if prev_close else 0

            return {
                "symbol": symbol.replace(".NS", "").replace("^", ""),
                "full_symbol": symbol,
                "ltp": round(float(ltp), 2),
                "prev_close": round(float(prev_close), 2),
                "change": round(float(change), 2),
                "pct_change": round(float(pct_change), 2),
                "high": round(float(meta.get("regularMarketDayHigh", ltp)), 2),
                "low": round(float(meta.get("regularMarketDayLow", ltp)), 2),
                "h52": round(float(meta.get("fiftyTwoWeekHigh", ltp)), 2),
                "l52": round(float(meta.get("fiftyTwoWeekLow", ltp)), 2),
                "currency": meta.get("currency", "INR"),
            }
    except Exception as e:
        print(f"[INFO] Live quote lookup for {symbol} skipped: {e}")
        return None

def generate_live_ticker_card_html(quote: Dict[str, Any], company_display: str = "") -> str:
    """Renders a sleek, compact, integrated live market data strip that blends naturally into articles."""
    is_positive = quote["change"] >= 0
    color = "#10b981" if is_positive else "#ef4444"  # Emerald green or Coral red
    bg_pill = "rgba(16, 185, 129, 0.12)" if is_positive else "rgba(239, 68, 68, 0.12)"
    sign = "+" if is_positive else ""
    icon = "▲" if is_positive else "▼"

    symbol_raw = quote["symbol"]
    if symbol_raw == "NSEI":
        display_name = "NIFTY 50"
        ticker_label = "INDEX"
    elif symbol_raw == "BSESN":
        display_name = "SENSEX"
        ticker_label = "INDEX"
    else:
        display_name = company_display or symbol_raw
        ticker_label = f"NSE: {symbol_raw}"

    return f"""
<div class="ipo-live-market-strip" style="margin: 16px 0 22px 0; padding: 10px 16px; background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 8px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; backdrop-filter: blur(4px);">
  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; padding-bottom: 8px; border-bottom: 1px solid rgba(148, 163, 184, 0.15);">
    <div style="display: flex; align-items: center; gap: 8px;">
      <span style="display: inline-block; width: 7px; height: 7px; border-radius: 50%; background-color: #10b981;"></span>
      <strong style="font-size: 0.95rem; font-weight: 700; color: #f8fafc; letter-spacing: -0.01em;">{display_name}</strong>
      <span style="font-size: 0.74rem; font-weight: 600; color: #94a3b8; background: rgba(148, 163, 184, 0.12); padding: 2px 6px; border-radius: 4px;">{ticker_label}</span>
    </div>
    <div style="display: flex; align-items: center; gap: 8px;">
      <span style="font-size: 1.15rem; font-weight: 800; color: #ffffff; letter-spacing: -0.01em;">₹{quote['ltp']:,.2f}</span>
      <span style="padding: 2px 7px; border-radius: 4px; font-weight: 700; font-size: 0.8rem; color: {color}; background-color: {bg_pill}; border: 1px solid {color}33;">
        {icon} {sign}₹{abs(quote['change']):,.2f} ({sign}{quote['pct_change']:.2f}%)
      </span>
    </div>
  </div>
  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px 16px; margin-top: 7px; font-size: 0.76rem; color: #94a3b8;">
    <span>Prev Close: <strong style="color: #e2e8f0; font-weight: 600;">₹{quote['prev_close']:,.2f}</strong></span>
    <span>Day Range: <strong style="color: #e2e8f0; font-weight: 600;">₹{quote['low']:,.2f} – ₹{quote['high']:,.2f}</strong></span>
    <span>52W Range: <strong style="color: #e2e8f0; font-weight: 600;">₹{quote['l52']:,.2f} – ₹{quote['h52']:,.2f}</strong></span>
    <span style="color: #38bdf8; font-weight: 600;">● Real-Time Feed</span>
  </div>
</div>
"""
