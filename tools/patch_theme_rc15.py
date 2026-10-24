import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"

# 1. Update style.css
css_path = THEME_DIR / "style.css"
css_text = css_path.read_text(encoding="utf-8")
css_text = css_text.replace("Version: 4.0.0-rc14", "Version: 4.0.0-rc15")
css_path.write_text(css_text, encoding="utf-8")
print("PASS: style.css updated.")

# 2. Update footer.php
footer_path = THEME_DIR / "footer.php"
footer_content = """<?php if ( ! defined( 'ABSPATH' ) ) exit; ?>

<!-- MORNING BRIEF NEWSLETTER CALLOUT -->
<div class="container">
\t<div class="morning-brief-banner">
\t\t<h3 class="morning-brief-title">The Morning Brief: Free Dalal Street Intelligence</h3>
\t\t<p class="morning-brief-sub">Get every day's primary market filings, grey market shifts, and allotment links delivered straight to your inbox at 8:00 AM IST.</p>
\t\t<form class="signup-form-inline" action="<?php echo esc_url( home_url( '/' ) ); ?>" method="get">
\t\t\t<input type="email" name="brief_email" class="signup-input" placeholder="Enter your email address" required>
\t\t\t<button type="submit" class="btn-signup">Subscribe Free</button>
\t\t</form>
\t</div>
</div>

<footer class="site-footer">
\t<div class="container">
\t\t<div class="footer-grid">
\t\t\t<div class="footer-brand-col">
\t\t\t\t<div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
\t\t\t\t\t<img src="<?php echo esc_url( get_template_directory_uri() . '/assets/logo-icon.webp' ); ?>" alt="IPO Bulletin" width="28" height="28" style="border-radius:4px; object-fit:contain; flex-shrink:0;">
\t\t\t\t\t<strong style="font-family:var(--font-headline); font-size:18px;"><span class="footer-logo-ipo">IPO</span><span class="logo-accent">Bulletin</span></strong>
\t\t\t\t</div>
\t\t\t\t<p style="font-size:13px; line-height:1.6; max-width:280px; color:var(--text-muted); margin-bottom:12px;">
\t\t\t\t\tIndependent, data-driven Indian IPO intelligence, grey market analysis, and SEBI filing tracking by the IPO Bulletin research desk.
\t\t\t\t</p>
\t\t\t\t<div class="footer-brand-meta" style="font-size:11px; color:#94A3B8;">
\t\t\t\t\t<span>Fast · Verified · Institutional Plain English</span>
\t\t\t\t</div>
\t\t\t</div>

\t\t\t<div>
\t\t\t\t<h4 class="footer-col-title"><?php esc_html_e( 'Primary Markets', 'ipobulletin' ); ?></h4>
\t\t\t\t<ul class="footer-nav">
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>"><?php esc_html_e( 'Upcoming IPOs', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>"><?php esc_html_e( 'Open now', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>"><?php esc_html_e( 'GMP Updates', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>"><?php esc_html_e( 'Recently listed', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>"><?php esc_html_e( 'Allotment status', 'ipobulletin' ); ?></a></li>
\t\t\t\t</ul>
\t\t\t</div>

\t\t\t<div>
\t\t\t\t<h4 class="footer-col-title"><?php esc_html_e( 'Research &amp; Data', 'ipobulletin' ); ?></h4>
\t\t\t\t<ul class="footer-nav">
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/category/ipo-guides/' ) ); ?>"><?php esc_html_e( 'IPO Guides &amp; FAQs', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/category/subscription-update/' ) ); ?>"><?php esc_html_e( 'Subscription Updates', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/category/ipo-news-analysis/' ) ); ?>"><?php esc_html_e( 'News &amp; Analysis', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/ipo-calendar/' ) ); ?>"><?php esc_html_e( 'IPO Calendar', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/listing-performance/' ) ); ?>"><?php esc_html_e( 'Listing Performance', 'ipobulletin' ); ?></a></li>
\t\t\t\t</ul>
\t\t\t</div>

\t\t\t<div>
\t\t\t\t<h4 class="footer-col-title"><?php esc_html_e( 'Editorial &amp; Trust', 'ipobulletin' ); ?></h4>
\t\t\t\t<ul class="footer-nav">
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>"><?php esc_html_e( 'About us', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/editorial-policy/' ) ); ?>"><?php esc_html_e( 'Editorial policy', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/corrections-policy/' ) ); ?>"><?php esc_html_e( 'Corrections policy', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/comment-policy/' ) ); ?>"><?php esc_html_e( 'Reader guidelines', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/contact-us/' ) ); ?>"><?php esc_html_e( 'Contact desk', 'ipobulletin' ); ?></a></li>
\t\t\t\t</ul>
\t\t\t</div>

\t\t\t<div>
\t\t\t\t<h4 class="footer-col-title"><?php esc_html_e( 'Legal &amp; Compliance', 'ipobulletin' ); ?></h4>
\t\t\t\t<ul class="footer-nav">
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/privacy-policy/' ) ); ?>"><?php esc_html_e( 'Privacy policy', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/terms-and-conditions/' ) ); ?>"><?php esc_html_e( 'Terms &amp; conditions', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/disclaimer/' ) ); ?>"><?php esc_html_e( 'SEBI Disclaimer', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/risk-disclosure/' ) ); ?>"><?php esc_html_e( 'Risk disclosure', 'ipobulletin' ); ?></a></li>
\t\t\t\t\t<li><a href="<?php echo esc_url( home_url( '/refund-and-cancellation-policy/' ) ); ?>"><?php esc_html_e( 'Refund policy', 'ipobulletin' ); ?></a></li>
\t\t\t\t</ul>
\t\t\t</div>
\t\t</div>

\t\t<div class="footer-disclaimer-box">
\t\t\t<p style="margin-bottom:8px;">
\t\t\t\t<strong>SEBI Compliance &amp; Risk Disclosure:</strong> IPO Bulletin is a financial publishing and data analytics service. It is not registered as an Investment Adviser (IA) or Research Analyst (RA) with the Securities and Exchange Board of India (SEBI). Nothing on this website constitutes financial advice, stock recommendation, or solicitation to invest. IPO investments carry equity market risks. Consult a certified financial advisor before making bidding decisions.
\t\t\t</p>
\t\t\t<p>© <?php echo gmdate( 'Y' ); ?> IPO Bulletin. All rights reserved.</p>
\t\t</div>
\t</div>
</footer>

<?php wp_footer(); ?>
</body>
</html>
"""
footer_path.write_text(footer_content, encoding="utf-8")
print("PASS: footer.php updated to 5 columns.")

# 3. Update live-indices.php
indices_path = THEME_DIR / "inc" / "live-indices.php"
indices_text = indices_path.read_text(encoding="utf-8")

# Replace ticker symbols in ipob_get_ticker_indices
indices_text = re.sub(
    r"\$symbols\s*=\s*array\(\s*'NIFTY 50'\s*=>\s*'\^NSEI',\s*'BANK NIFTY'\s*=>\s*'\^NSEBANK',\s*'SENSEX'\s*=>\s*'\^BSESN',\s*\);",
    """$symbols = array(
\t\t'NIFTY 50'    => '^NSEI',
\t\t'BANK NIFTY'  => '^NSEBANK',
\t\t'SENSEX'      => '^BSESN',
\t\t'INDIA VIX'   => '^INDIAVIX',
\t\t'GOLD'        => 'GC=F',
\t\t'BRENT CRUDE' => 'BZ=F',
\t\t'USDINR'      => 'INR=X',
\t);""",
    indices_text
)

# Add INDIA VIX to ipob_get_all_indian_indices
old_all_ind = """\t$symbols = array(
\t\t'SENSEX'            => '^BSESN',
\t\t'NIFTY 50'          => '^NSEI',
\t\t'NIFTY BANK'        => '^NSEBANK',
\t\t'NIFTY IT'          => '^CNXIT',"""

new_all_ind = """\t$symbols = array(
\t\t'SENSEX'            => '^BSESN',
\t\t'NIFTY 50'          => '^NSEI',
\t\t'NIFTY BANK'        => '^NSEBANK',
\t\t'INDIA VIX'         => '^INDIAVIX',
\t\t'NIFTY IT'          => '^CNXIT',"""

if old_all_ind in indices_text:
    indices_text = indices_text.replace(old_all_ind, new_all_ind)

indices_path.write_text(indices_text, encoding="utf-8")
print("PASS: inc/live-indices.php updated.")

# 4. Update functions.php
func_path = THEME_DIR / "functions.php"
func_text = func_path.read_text(encoding="utf-8")

old_func_block = """\t$nifty50_val = ! empty( $indices['NIFTY 50']['value'] ) ? number_format( (float) $indices['NIFTY 50']['value'], 2 ) : '—';
\t$nifty50_pct = isset( $indices['NIFTY 50']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['NIFTY 50']['change_pct'] ) : '';

\t$sensex_val = ! empty( $indices['SENSEX']['value'] ) ? number_format( (float) $indices['SENSEX']['value'], 2 ) : '—';
\t$sensex_pct = isset( $indices['SENSEX']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['SENSEX']['change_pct'] ) : '';

\t$usdinr_val = ! empty( $indices['USDINR']['value'] ) ? number_format( (float) $indices['USDINR']['value'], 2 ) : '—';

\treturn array(
\t\t'status'     => $status,
\t\t'usdinr'     => $usdinr_val,
\t\t'nifty50'    => $nifty50_val,
\t\t'nifty_chg'  => $nifty50_pct,
\t\t'sensex'     => $sensex_val,
\t\t'sensex_chg' => $sensex_pct,
\t\t'timestamp'  => $timestamp,
\t);"""

new_func_block = """\t$nifty50_val = ! empty( $indices['NIFTY 50']['value'] ) ? number_format( (float) $indices['NIFTY 50']['value'], 2 ) : '—';
\t$nifty50_pct = isset( $indices['NIFTY 50']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['NIFTY 50']['change_pct'] ) : '';

\t$banknifty_val = ! empty( $indices['BANK NIFTY']['value'] ) ? number_format( (float) $indices['BANK NIFTY']['value'], 2 ) : '—';
\t$banknifty_pct = isset( $indices['BANK NIFTY']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['BANK NIFTY']['change_pct'] ) : '';

\t$sensex_val = ! empty( $indices['SENSEX']['value'] ) ? number_format( (float) $indices['SENSEX']['value'], 2 ) : '—';
\t$sensex_pct = isset( $indices['SENSEX']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['SENSEX']['change_pct'] ) : '';

\t$vix_val = ! empty( $indices['INDIA VIX']['value'] ) ? number_format( (float) $indices['INDIA VIX']['value'], 2 ) : '—';
\t$vix_pct = isset( $indices['INDIA VIX']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['INDIA VIX']['change_pct'] ) : '';

\t$gold_val = ! empty( $indices['GOLD']['value'] ) ? number_format( (float) $indices['GOLD']['value'], 2 ) : '—';
\t$gold_pct = isset( $indices['GOLD']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['GOLD']['change_pct'] ) : '';

\t$crude_val = ! empty( $indices['BRENT CRUDE']['value'] ) ? number_format( (float) $indices['BRENT CRUDE']['value'], 2 ) : '—';
\t$crude_pct = isset( $indices['BRENT CRUDE']['change_pct'] ) ? sprintf( '%+.2f%%', $indices['BRENT CRUDE']['change_pct'] ) : '';

\t$usdinr_val = ! empty( $indices['USDINR']['value'] ) ? number_format( (float) $indices['USDINR']['value'], 2 ) : '—';

\treturn array(
\t\t'status'        => $status,
\t\t'usdinr'        => $usdinr_val,
\t\t'nifty50'       => $nifty50_val,
\t\t'nifty_chg'     => $nifty50_pct,
\t\t'banknifty'     => $banknifty_val,
\t\t'banknifty_chg' => $banknifty_pct,
\t\t'sensex'        => $sensex_val,
\t\t'sensex_chg'    => $sensex_pct,
\t\t'vix'           => $vix_val,
\t\t'vix_chg'       => $vix_pct,
\t\t'gold'          => $gold_val,
\t\t'gold_chg'      => $gold_pct,
\t\t'crude'         => $crude_val,
\t\t'crude_chg'     => $crude_pct,
\t\t'timestamp'     => $timestamp,
\t);"""

if old_func_block in func_text:
    func_text = func_text.replace(old_func_block, new_func_block)
else:
    func_text = re.sub(
        r"\$nifty50_val = ! empty\( \$indices\['NIFTY 50'\]\['value'\] \).*?return array\(.*?'timestamp'\s*=>\s*\$timestamp,\s*\);",
        new_func_block.strip(),
        func_text,
        flags=re.DOTALL
    )

func_path.write_text(func_text, encoding="utf-8")
print("PASS: functions.php updated.")

# 5. Update header.php
header_path = THEME_DIR / "header.php"
header_text = header_path.read_text(encoding="utf-8")

old_ticker_block = """\t\t<?php if ( ! empty( $market['nifty50'] ) && '—' !== $market['nifty50'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="NSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="NSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">NIFTY 50</span>
\t\t\t\t<span class="ticker-val tnum"><?php echo esc_html( $market['nifty50'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['nifty_chg'] ) && '—' !== $market['nifty_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['sensex'] ) && '—' !== $market['sensex'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="BSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="BSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">SENSEX</span>
\t\t\t\t<span class="ticker-val tnum"><?php echo esc_html( $market['sensex'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['sensex_chg'] ) && '—' !== $market['sensex_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['usdinr'] ) && '—' !== $market['usdinr'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="USD / INR rate as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="USD / INR rate as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">USD / INR</span>
\t\t\t\t<span class="ticker-val tnum">₹<?php echo esc_html( $market['usdinr'] ); ?></span>
\t\t\t</div>
\t\t<?php endif; ?>"""

new_ticker_block = """\t\t<?php if ( ! empty( $market['nifty50'] ) && '—' !== $market['nifty50'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="NSE benchmark index as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="NSE benchmark index as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">NIFTY 50</span>
\t\t\t\t<span class="ticker-val tnum"><?php echo esc_html( $market['nifty50'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['nifty_chg'] ) && '—' !== $market['nifty_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['banknifty'] ) && '—' !== $market['banknifty'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="NSE banking sector index as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="NSE banking sector index as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">BANK NIFTY</span>
\t\t\t\t<span class="ticker-val tnum"><?php echo esc_html( $market['banknifty'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['banknifty_chg'] ) && '—' !== $market['banknifty_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['banknifty_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['banknifty_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['sensex'] ) && '—' !== $market['sensex'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="BSE benchmark index as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="BSE benchmark index as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">SENSEX</span>
\t\t\t\t<span class="ticker-val tnum"><?php echo esc_html( $market['sensex'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['sensex_chg'] ) && '—' !== $market['sensex_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['vix'] ) && '—' !== $market['vix'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="India Volatility Index as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="India Volatility Index as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">INDIA VIX</span>
\t\t\t\t<span class="ticker-val tnum"><?php echo esc_html( $market['vix'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['vix_chg'] ) && '—' !== $market['vix_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['vix_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['vix_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['gold'] ) && '—' !== $market['gold'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="Gold (COMEX $/oz) as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="Gold (COMEX $/oz) as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">GOLD</span>
\t\t\t\t<span class="ticker-val tnum">$<?php echo esc_html( $market['gold'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['gold_chg'] ) && '—' !== $market['gold_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['gold_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['gold_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['crude'] ) && '—' !== $market['crude'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="Brent Crude Oil ($/bbl) as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="Brent Crude Oil ($/bbl) as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">CRUDE</span>
\t\t\t\t<span class="ticker-val tnum">$<?php echo esc_html( $market['crude'] ); ?></span>
\t\t\t\t<?php if ( ! empty( $market['crude_chg'] ) && '—' !== $market['crude_chg'] ) : ?>
\t\t\t\t\t<?php $is_down = strpos( $market['crude_chg'], '-' ) === 0; ?>
\t\t\t\t\t<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['crude_chg'] ); ?></span>
\t\t\t\t<?php endif; ?>
\t\t\t</div>
\t\t<?php endif; ?>
\t\t<?php if ( ! empty( $market['usdinr'] ) && '—' !== $market['usdinr'] ) : ?>
\t\t\t<div class="ticker-item" data-tooltip="USD / INR rate as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="USD / INR rate as of <?php echo esc_attr( $market['timestamp'] ); ?>">
\t\t\t\t<span class="ticker-label">USD / INR</span>
\t\t\t\t<span class="ticker-val tnum">₹<?php echo esc_html( $market['usdinr'] ); ?></span>
\t\t\t</div>
\t\t<?php endif; ?>"""

if old_ticker_block in header_text:
    header_text = header_text.replace(old_ticker_block, new_ticker_block)
else:
    header_text = re.sub(
        r"<\?php if \( ! empty\( \$market\['nifty50'\] \).*?₹<\?php echo esc_html\( \$market\['usdinr'\] \); \?></span>\s*</div>\s*<\?php endif; \?>",
        new_ticker_block.strip(),
        header_text,
        flags=re.DOTALL
    )

header_path.write_text(header_text, encoding="utf-8")
print("PASS: header.php updated.")
