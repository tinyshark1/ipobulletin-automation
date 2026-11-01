import os
import subprocess
import tempfile
import shutil
from pathlib import Path

ROOT = Path(".").resolve()
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"
STYLE_CSS_URI = (THEME_DIR / "style.css").as_uri()

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROOF_DIR = ROOT / "n36" / "proof"
PROOF_DIR.mkdir(parents=True, exist_ok=True)

ARTIFACT_DIR = Path(r"C:\Users\Raj K Verma\.gemini\antigravity\brain\b6e68f2f-a515-4509-b3de-93ac8368afe0\screenshots")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

HTML_CONTENT = f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>IPO Bulletin — Ticker & Header Proof</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{STYLE_CSS_URI}">
  <style>
    body {{
      margin: 0;
      padding: 0;
      background: var(--bg-page);
      font-family: var(--font-body);
      color: var(--text-main);
    }}
  </style>
</head>
<body>
<!-- TICKER STRIP -->
<div class="ticker-bar">
	<div class="ticker-inner">
		<span class="ticker-timestamp" id="ipob-ticker-clock" title="Current Indian Standard Time (IST)">
			<span class="pulse-dot" style="background:#10B981; width:8px; height:8px; border-radius:50%; display:inline-block;"></span>
			<span class="ticker-clock-time" data-ist-clock>1 Nov 2026, 14:15 IST</span>
		</span>
		<span class="ticker-source-tag" title="Market Data Attribution">
			<span class="ticker-source-label">Market data via IPO Bulletin</span>
		</span>
		<div class="ticker-item" data-tooltip="NIFTY 50 as of 31 Oct, 15:30 IST" title="NIFTY 50 as of 31 Oct, 15:30 IST">
			<span class="ticker-label">NIFTY 50</span>
			<span class="ticker-val tnum">24,205.35</span>
			<span class="ticker-delta up">+0.38%</span>
		</div>
		<div class="ticker-item" data-tooltip="BANK NIFTY as of 31 Oct, 15:30 IST" title="BANK NIFTY as of 31 Oct, 15:30 IST">
			<span class="ticker-label">BANK NIFTY</span>
			<span class="ticker-val tnum">51,550.80</span>
			<span class="ticker-delta up">+0.45%</span>
		</div>
		<div class="ticker-item" data-tooltip="SENSEX as of 31 Oct, 15:30 IST" title="SENSEX as of 31 Oct, 15:30 IST">
			<span class="ticker-label">SENSEX</span>
			<span class="ticker-val tnum">79,389.06</span>
			<span class="ticker-delta up">+0.42%</span>
		</div>
		<div class="ticker-item" data-tooltip="INDIA VIX as of 31 Oct, 15:30 IST" title="INDIA VIX as of 31 Oct, 15:30 IST">
			<span class="ticker-label">INDIA VIX</span>
			<span class="ticker-val tnum">15.55</span>
			<span class="ticker-delta down">-1.20%</span>
		</div>
		<div class="ticker-item" data-tooltip="Gold (COMEX futures, USD/oz) as of 31 Oct, 17:00 IST" title="Gold (COMEX futures, USD/oz) as of 31 Oct, 17:00 IST">
			<span class="ticker-label">Gold (USD/oz)</span>
			<span class="ticker-val tnum">$2,748.20</span>
			<span class="ticker-delta up">+0.15%</span>
		</div>
		<div class="ticker-item" data-tooltip="Brent (futures, USD/bbl) as of 31 Oct, 17:00 IST" title="Brent (futures, USD/bbl) as of 31 Oct, 17:00 IST">
			<span class="ticker-label">Brent (USD/bbl)</span>
			<span class="ticker-val tnum">$73.10</span>
			<span class="ticker-delta down">-0.28%</span>
		</div>
		<div class="ticker-item" data-tooltip="USD / INR rate as of 31 Oct, 17:00 IST" title="USD / INR rate as of 31 Oct, 17:00 IST">
			<span class="ticker-label">USD / INR</span>
			<span class="ticker-val tnum">₹84.08</span>
			<span class="ticker-delta up">+0.02%</span>
		</div>
	</div>
</div>

<header class="site-header">
  <div class="header-main container">
    <div class="header-brand">
      <span style="font-weight:800; font-size:20px; color:#1E3A8A;">IPO <span style="color:#0D9488;">BULLETIN</span></span>
    </div>
    <div style="font-size:13px; color:var(--text-muted); font-weight:600;">India's Independent IPO Research Authority</div>
  </div>
</header>

<main class="container" style="padding-top:24px;">
  <h1 style="font-size:24px; font-weight:700;">Market Pulse & Ticker Bar Verification</h1>
  <p style="color:var(--text-muted); font-size:14px;">Confirming USD/INR visibility, no text clipping, and responsive horizontal scrolling on mobile.</p>
</main>
</body>
</html>
"""

def main():
    temp_html = ROOT / "tools" / "temp_ticker_proof.html"
    temp_html.write_text(HTML_CONTENT, encoding="utf-8")
    file_url = temp_html.as_uri()

    viewports = [
        ("desktop_1280", 1280, 600),
        ("mobile_390", 390, 600),
    ]

    for label, w, h in viewports:
        out_proof = PROOF_DIR / f"ticker_{label}.png"
        out_artifact = ARTIFACT_DIR / f"ticker_{label}.png"
        with tempfile.TemporaryDirectory() as td:
            cmd = [
                CHROME_EXE,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                f"--user-data-dir={td}",
                f"--window-size={w},{h}",
                f"--screenshot={out_proof}",
                file_url,
            ]
            print(f"[CAPTURE] {label} ({w}x{h}) -> {out_proof}...")
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if out_proof.exists():
                print(f"[OK] Saved {out_proof.name} ({out_proof.stat().st_size:,} bytes)")
                shutil.copy2(out_proof, out_artifact)
                print(f"[OK] Copied to artifact: {out_artifact}")
            else:
                print(f"[ERROR] Failed to capture: {res.stderr}")

    if temp_html.exists():
        temp_html.unlink()

if __name__ == "__main__":
    main()
