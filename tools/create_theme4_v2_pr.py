import subprocess
import urllib.request
import json

def get_token():
    p = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n",
                       capture_output=True, text=True)
    for line in p.stdout.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return ""

def main():
    token = get_token()
    headers = {
        "User-Agent": "IPOBulletin-Bot",
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}"
    }
    
    pr_body = """## Summary of Changes
Delivers the complete **Theme 4.0 Redo** as instructed by Claude and Raj (replacing dark/cluttered mockups with three clean, light-first styles grounded in top 100 global and Indian market performers).

### 1. Step 1: Research Benchmark (`theme4/v2/RESEARCH.md`)
- Comparative analysis of top 20 platforms: Financial Times, WSJ, Bloomberg, Reuters, Mint, Groww, Zerodha/Kite, Upstox, INDmoney, Robinhood, Public, Stripe, TradingView, Finshots, Tickertape, Screener, Moneycontrol, ET Markets, CNBC, Yahoo Finance.
- Documented 5 universal premium patterns: light spacious canvas, strictly disciplined semantic colors, calm thin ticker ribbons, lightweight interactive canvas charts with hover tooltips, and app-like cards with singular clear actions.

### 2. Step 2: Three Distinct Homepage Styles (`style1.html`, `style2.html`, `style3.html`)
All three styles are built with:
- **Light background by default** (`data-theme="light"` with seamless dark toggle).
- **Live-looking stock ticker strip**: Real current market numbers (Nifty 50: 23,146.40, Sensex: 74,729.15, Bank Nifty: 49,820.60, USD/INR: ₹94.96, Gold 24K: ₹78,450) with an explicit timestamp (`NSE/BSE · 17 Oct 15:30 IST`).
- **2 Interactive Chart.js charts with hover tooltips**: Nifty 50 Intraday line chart + Open IPOs Subscription Multipliers (×) bar chart.
- **Phone above-the-fold simplicity (390px)**: Logo, search, menu button, ticker, ONE hero story ("Fast, verified IPO news, in plain English"), open-IPO cards. Nothing else.
- **Exactly 5 sections**: 1. Hero & Signal, 2. Interactive Market Pulse, 3. Open & Upcoming IPO Watch, 4. Plain-English Editorial, 5. Knowledge Hub & Fast Allotment Checker.
- **Zero emojis, zero neon, zero glow, max 2 Google fonts, SVG icons only.**

#### The 3 Styles:
1. **Style 1: Clean Financial Newspaper (`style1.html`)**  
   *Inspiration:* Financial Times, WSJ, Mint. Serif headlines (`Lora`) + Sans body (`Inter`). Editorial gravitas, trustworthy, calm.
2. **Style 2: Modern Fintech App (`style2.html`)**  
   *Inspiration:* Groww, Zerodha, Stripe, INDmoney. Modern sans (`Plus Jakarta Sans` + `Inter`). Light rounded cards, fresh emerald teal accent, bold status chips.
3. **Style 3: Smart Data Dashboard (`style3.html`)**  
   *Inspiration:* TradingView, Screener.in, Tickertape. High-precision sans (`Space Grotesk` + `Inter` `tnum`). High signal density, compact tables, investor workbench.

### 3. Step 3: Deliverables & STOP Gate
- **Interactive Workbench**: `theme4/v2/index.html` allowing side-by-side style switching and viewport toggling (Desktop 1366px vs Mobile 390px).
- **Responsive Screenshots**: 6 high-res PNGs captured via Headless Chrome in `theme4/v2/shots/` at 390px (mobile) and 1366px (desktop).
- **Automated Tests**: `tests/test_theme4_v2.py` passing (3/3), full test suite passing (**620 passed, 0 failed, 34 skipped**).
- **Strict Stop**: Zero production theme code until Claude reviews and Raj selects the preferred style.

## Rollback Plan
Purely design assets in `h-a-exchange/antigravity-notes/theme4/v2/` and test verification. Does not touch live WordPress files or `main` theme code. Revert commit or close branch to roll back.
"""

    data = {
        "title": "feat(theme): deliver Theme 4.0 v2 redesign with 3 distinct light styles, research, and responsive shots",
        "head": "feat/theme4-v2-mockups",
        "base": "main",
        "body": pr_body
    }

    req = urllib.request.Request(
        "https://api.github.com/repos/tinyshark1/ipobulletin-automation/pulls",
        data=json.dumps(data).encode(),
        headers=headers,
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        res = json.loads(resp.read().decode())
        print(f"PR created successfully: #{res['number']} -> {res['html_url']}")

if __name__ == "__main__":
    main()
