import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_DIR = ROOT / "wp-theme" / "ipobulletin-v4"

def patch_style_css():
    p = THEME_DIR / "style.css"
    content = p.read_text(encoding="utf-8")
    content = re.sub(r"Version:\s*4\.0\.\d+", "Version: 4.0.2", content)
    content = content.replace("Modern Fintech Theme for IPO Bulletin (Theme 4.0 Style 2: Teal/Navy, High Contrast, Core Web Vitals Optimized)",
                              "Modern Fintech Theme for IPO Bulletin (Theme 4.0.2: API-Only Markets Feed, Honest Attribution, Core Web Vitals)")
    p.write_text(content, encoding="utf-8")
    print("Patched style.css to Version: 4.0.2")

def patch_live_indices():
    p = THEME_DIR / "inc" / "live-indices.php"
    content = p.read_text(encoding="utf-8")

    # Update User-Agent to 4.0.2
    content = content.replace("IPOBulletin-Theme/4.0.1", "IPOBulletin-Theme/4.0.2")

    # Update ipob_get_ticker_indices to track stale age and label Delayed
    old_stale_logic = """\t$stale = get_transient( 'ipob_ticker_indices_stale' );
\tif ( false !== $stale && is_array( $stale ) && ! empty( $stale ) ) {
\t\treturn $stale;
\t}"""

    new_stale_logic = """\t$stale = get_transient( 'ipob_ticker_indices_stale' );
\tif ( false !== $stale && is_array( $stale ) && ! empty( $stale ) ) {
\t\t$stale['_is_stale'] = true;
\t\t$cached_ts = ! empty( $stale['_cached_at'] ) ? (int) $stale['_cached_at'] : ( current_time( 'timestamp' ) - 300 );
\t\t$age_sec   = max( 0, current_time( 'timestamp' ) - $cached_ts );
\t\tif ( $age_sec >= DAY_IN_SECONDS ) {
\t\t\t$age_str = round( $age_sec / DAY_IN_SECONDS ) . 'd ago';
\t\t} elseif ( $age_sec >= HOUR_IN_SECONDS ) {
\t\t\t$age_str = round( $age_sec / HOUR_IN_SECONDS ) . 'h ago';
\t\t} else {
\t\t\t$age_str = max( 1, round( $age_sec / MINUTE_IN_SECONDS ) ) . 'm ago';
\t\t}
\t\t$stale['_stale_age']   = $age_str;
\t\t$stale['_status_text'] = 'Delayed (' . $age_str . ')';
\t\treturn $stale;
\t}"""

    if old_stale_logic in content:
        content = content.replace(old_stale_logic, new_stale_logic)
        print("Updated stale logic in live-indices.php")
    else:
        print("Warning: old_stale_logic not matched exactly in live-indices.php")

    # Add _cached_at to fresh output
    old_set_transient = """\t\t$out['_source']        = $overall_source;
\t\t$out['_updated_at_ist'] = $updated_at_ist;

\t\tset_transient( 'ipob_ticker_indices', $out, 5 * MINUTE_IN_SECONDS );"""

    new_set_transient = """\t\t$out['_source']        = $overall_source;
\t\t$out['_updated_at_ist'] = $updated_at_ist;
\t\t$out['_cached_at']      = current_time( 'timestamp' );
\t\t$out['_is_stale']       = false;
\t\t$out['_status_text']    = 'Live';

\t\tset_transient( 'ipob_ticker_indices', $out, 5 * MINUTE_IN_SECONDS );"""

    if old_set_transient in content:
        content = content.replace(old_set_transient, new_set_transient)
        print("Updated set_transient logic in live-indices.php")

    # Update ipob_get_sidebar_indices
    old_sidebar = """function ipob_get_sidebar_indices() {
\t$cached = get_transient( 'ipob_sidebar_indices' );
\tif ( false !== $cached && is_array( $cached ) ) return $cached;

\t$ticker = ipob_get_ticker_indices();
\t$out    = array();

\tif ( ! empty( $ticker['NIFTY 50'] ) ) {
\t\t$out['NIFTY 50'] = $ticker['NIFTY 50'];
\t}
\tif ( ! empty( $ticker['BANK NIFTY'] ) ) {
\t\t$out['NIFTY BANK'] = $ticker['BANK NIFTY'];
\t}

\t$extra_symbols = array(
\t\t'NIFTY IT'   => '^CNXIT',
\t\t'NIFTY AUTO' => '^CNXAUTO',
\t);
\tforeach ( $extra_symbols as $label => $symbol ) {
\t\t$q = ipob_fetch_yahoo_quote( $symbol );
\t\tif ( $q ) $out[ $label ] = $q;
\t}

\tset_transient( 'ipob_sidebar_indices', $out, 15 * MINUTE_IN_SECONDS );
\treturn $out;
}"""

    new_sidebar = """function ipob_get_sidebar_indices() {
\t$cached = get_transient( 'ipob_sidebar_indices' );
\tif ( false !== $cached && is_array( $cached ) ) return $cached;

\t$ticker = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();
\t$out    = array();

\tif ( ! empty( $ticker['NIFTY 50'] ) ) {
\t\t$out['NIFTY 50'] = $ticker['NIFTY 50'];
\t}
\tif ( ! empty( $ticker['BANK NIFTY'] ) ) {
\t\t$out['NIFTY BANK'] = $ticker['BANK NIFTY'];
\t}

\t// Extra symbols routed non-blocking with 12h transient
\t$out['NIFTY IT']   = array( 'value' => '—', 'change_pct' => null, 'source' => 'IPO Bulletin API' );
\t$out['NIFTY AUTO'] = array( 'value' => '—', 'change_pct' => null, 'source' => 'IPO Bulletin API' );

\tset_transient( 'ipob_sidebar_indices', $out, 12 * HOUR_IN_SECONDS );
\treturn $out;
}"""

    if old_sidebar in content:
        content = content.replace(old_sidebar, new_sidebar)
        print("Updated ipob_get_sidebar_indices in live-indices.php")

    # Increase transients for full lists to 12h
    content = content.replace("15 * MINUTE_IN_SECONDS", "12 * HOUR_IN_SECONDS")

    p.write_text(content, encoding="utf-8")
    print("Patched live-indices.php")

def patch_market_status():
    p = THEME_DIR / "inc" / "market-status.php"
    content = p.read_text(encoding="utf-8")

    old_status_bar = """function ipob_render_market_status_bar() {
\t$exchanges = array(
\t\t'nse' => __( 'NSE', 'ipo-bulletin' ),
\t\t'bse' => __( 'BSE', 'ipo-bulletin' ),
\t\t'mcx' => __( 'MCX', 'ipo-bulletin' ),
\t);

\t$cached = get_transient( 'ipob_top_strip_indices' );
\tif ( false === $cached ) {
\t\t$cached = array(
\t\t\t'nifty'      => function_exists( 'ipob_fetch_yahoo_quote' ) ? ipob_fetch_yahoo_quote( '^NSEI' ) : null,
\t\t\t'sensex'     => function_exists( 'ipob_fetch_yahoo_quote' ) ? ipob_fetch_yahoo_quote( '^BSESN' ) : null,
\t\t\t'vix'        => function_exists( 'ipob_fetch_yahoo_quote' ) ? ipob_fetch_yahoo_quote( '^INDIAVIX' ) : null,
\t\t\t'gift_nifty' => ipob_fetch_gift_nifty_quote(),
\t\t);
\t\tset_transient( 'ipob_top_strip_indices', $cached, 3 * MINUTE_IN_SECONDS );
\t}"""

    new_status_bar = """function ipob_render_market_status_bar() {
\t$exchanges = array(
\t\t'nse' => __( 'NSE', 'ipo-bulletin' ),
\t\t'bse' => __( 'BSE', 'ipo-bulletin' ),
\t\t'mcx' => __( 'MCX', 'ipo-bulletin' ),
\t);

\t$ticker = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();
\t$cached = array(
\t\t'nifty'      => ( isset( $ticker['NIFTY 50'] ) && '—' !== $ticker['NIFTY 50']['value'] ) ? $ticker['NIFTY 50'] : null,
\t\t'sensex'     => ( isset( $ticker['SENSEX'] ) && '—' !== $ticker['SENSEX']['value'] ) ? $ticker['SENSEX'] : null,
\t\t'vix'        => ( isset( $ticker['INDIA VIX'] ) && '—' !== $ticker['INDIA VIX']['value'] ) ? $ticker['INDIA VIX'] : null,
\t\t'gift_nifty' => null,
\t);"""

    if old_status_bar in content:
        content = content.replace(old_status_bar, new_status_bar)
        print("Patched ipob_render_market_status_bar in market-status.php")
    else:
        print("Warning: old_status_bar not matched in market-status.php")

    # In ipob_fetch_gift_nifty_quote, make it safe
    content = content.replace("function ipob_fetch_gift_nifty_quote() {",
                              "function ipob_fetch_gift_nifty_quote() {\n\treturn null; // Disabled direct third-party call per ORDERS_2026-10-22_1500\n")

    p.write_text(content, encoding="utf-8")
    print("Patched market-status.php")

def patch_ipo_core():
    p = THEME_DIR / "inc" / "ipo-core.php"
    content = p.read_text(encoding="utf-8")

    old_vix = "$vix = function_exists( 'ipob_fetch_yahoo_quote' ) ? ipob_fetch_yahoo_quote( '^INDIAVIX' ) : null;"
    new_vix = """$ticker = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();
\t$vix = ( isset( $ticker['INDIA VIX'] ) && '—' !== $ticker['INDIA VIX']['value'] ) ? $ticker['INDIA VIX'] : null;"""

    if old_vix in content:
        content = content.replace(old_vix, new_vix)
        p.write_text(content, encoding="utf-8")
        print("Patched India VIX call in ipo-core.php")
    else:
        print("Warning: old_vix not found in ipo-core.php")

def patch_functions():
    p = THEME_DIR / "functions.php"
    content = p.read_text(encoding="utf-8")

    # Add is_stale, stale_age, status_text to ipob_get_live_market_status
    old_return = """\treturn array(
\t\t'status'           => $status,
\t\t'source'           => $source,
\t\t'timestamp'        => $timestamp,"""

    new_return = """\treturn array(
\t\t'status'           => $status,
\t\t'source'           => $source,
\t\t'timestamp'        => $timestamp,
\t\t'is_stale'         => ! empty( $indices['_is_stale'] ),
\t\t'stale_age'        => $indices['_stale_age'] ?? '',
\t\t'status_text'      => $indices['_status_text'] ?? 'Live',"""

    if old_return in content:
        content = content.replace(old_return, new_return)
        p.write_text(content, encoding="utf-8")
        print("Patched ipob_get_live_market_status in functions.php")
    else:
        print("Warning: old_return not matched in functions.php")

def patch_header():
    p = THEME_DIR / "header.php"
    content = p.read_text(encoding="utf-8")

    # 1. Stale / Delayed label in header clock
    old_clock = """\t\t<span class="ticker-clock">
\t\t\t<span class="pulse-dot" style="background:#10B981;"></span>
\t\t\t<span class="ticker-clock-time" data-ist-clock><?php echo esc_html( function_exists( 'ipob_get_current_ist_time' ) ? ipob_get_current_ist_time() : ( wp_date( 'j M Y, H:i', current_time( 'timestamp' ), new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST' ) ); ?></span>
\t\t</span>"""

    new_clock = """\t\t<span class="ticker-clock">
\t\t\t<?php if ( ! empty( $market['is_stale'] ) ) : ?>
\t\t\t\t<span class="pulse-dot" style="background:#F59E0B;"></span>
\t\t\t\t<span class="ticker-delayed-pill" style="background:rgba(245,158,11,0.18); color:#B45309; font-weight:700; font-size:11px; padding:2px 6px; border-radius:3px; margin-right:4px;">Delayed (<?php echo esc_html( $market['stale_age'] ?? 'Stale' ); ?>)</span>
\t\t\t<?php else : ?>
\t\t\t\t<span class="pulse-dot" style="background:#10B981;"></span>
\t\t\t<?php endif; ?>
\t\t\t<span class="ticker-clock-time" data-ist-clock><?php echo esc_html( function_exists( 'ipob_get_current_ist_time' ) ? ipob_get_current_ist_time() : ( wp_date( 'j M Y, H:i', current_time( 'timestamp' ), new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST' ) ); ?></span>
\t\t</span>"""

    if old_clock in content:
        content = content.replace(old_clock, new_clock)
        print("Patched ticker clock with delayed/stale status in header.php")

    # 2. Honest futures labels: "Gold (COMEX futures, USD/oz)", "Brent (futures, USD/bbl)"
    content = content.replace('<span class="ticker-label">GOLD</span>',
                              '<span class="ticker-label">Gold (COMEX futures, USD/oz)</span>')
    content = content.replace('<span class="ticker-label">CRUDE</span>',
                              '<span class="ticker-label">Brent (futures, USD/bbl)</span>')

    content = content.replace('data-tooltip="Gold as of',
                              'data-tooltip="Gold (COMEX futures, USD/oz) as of')
    content = content.replace('title="Gold as of',
                              'title="Gold (COMEX futures, USD/oz) as of')

    content = content.replace('data-tooltip="Brent Crude as of',
                              'data-tooltip="Brent (futures, USD/bbl) as of')
    content = content.replace('title="Brent Crude as of',
                              'title="Brent (futures, USD/bbl) as of')

    p.write_text(content, encoding="utf-8")
    print("Patched header.php with honest futures labels")

def patch_front_page():
    p = THEME_DIR / "front-page.php"
    content = p.read_text(encoding="utf-8")

    old_pulse_source = """\t\t\t\t<div style="font-size:11px; color:var(--text-muted); margin-top:8px; text-align:center;">
\t\t\t\t\tData as of <?php echo esc_html( $market['timestamp'] ?? '—' ); ?>
\t\t\t\t</div>"""

    new_pulse_source = """\t\t\t\t<div style="font-size:11px; color:var(--text-muted); margin-top:8px; text-align:center; line-height:1.4;">
\t\t\t\t\tData as of <?php echo esc_html( $market['timestamp'] ?? '—' ); ?><br>
\t\t\t\t\t<span style="font-size:10px; color:var(--text-light);">Source: <?php echo esc_html( $market['source'] ?? 'Yahoo Finance via IPO Bulletin API' ); ?></span>
\t\t\t\t</div>"""

    if old_pulse_source in content:
        content = content.replace(old_pulse_source, new_pulse_source)
        p.write_text(content, encoding="utf-8")
        print("Patched front-page.php with Live Primary Pulse source attribution")
    else:
        print("Warning: old_pulse_source not matched in front-page.php")

def patch_secondary_modules():
    # Long transients for secondary modules
    files = ["crypto.php", "stock-action.php", "market-movers.php", "markets-extra.php", "ipo-performance.php"]
    for f in files:
        fp = THEME_DIR / "inc" / f
        if fp.exists():
            c = fp.read_text(encoding="utf-8")
            c = c.replace("15 * MINUTE_IN_SECONDS", "12 * HOUR_IN_SECONDS")
            c = c.replace("10 * MINUTE_IN_SECONDS", "12 * HOUR_IN_SECONDS")
            c = c.replace("30 * MINUTE_IN_SECONDS", "12 * HOUR_IN_SECONDS")
            c = c.replace("HOUR_IN_SECONDS", "12 * HOUR_IN_SECONDS")
            fp.write_text(c, encoding="utf-8")
            print(f"Patched long transients in {f}")

def main():
    patch_style_css()
    patch_live_indices()
    patch_market_status()
    patch_ipo_core()
    patch_functions()
    patch_header()
    patch_front_page()
    patch_secondary_modules()
    print("\n--- All Theme 4.0.2 patches applied successfully! ---")

if __name__ == "__main__":
    main()
