import re

path = r"C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\wp-theme\ipobulletin-v4\functions.php"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

start_marker = "/** ---------- Helper: Live Market Data with Timestamp ---------- */"
end_marker = "/**\n * Clean up content hierarchy safely"
if end_marker not in content:
    end_marker = "/**\r\n * Clean up content hierarchy safely"

s_idx = content.find(start_marker)
e_idx = content.find(end_marker)
if s_idx == -1 or e_idx == -1:
    raise ValueError(f"Markers not found: start={s_idx}, end={e_idx}")

new_func = """/** ---------- Helper: Live Market Data with Timestamp ---------- */
function ipob_get_live_market_status() {
\t$indices = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();

\t$source = ! empty( $indices['_source'] ) ? $indices['_source'] : 'Yahoo Finance via IPO Bulletin API';
\t$timestamp = ! empty( $indices['_updated_at_ist'] ) ? $indices['_updated_at_ist'] : '';

\tif ( empty( $timestamp ) ) {
\t\tif ( ! empty( $indices['NIFTY 50']['as_of'] ) ) {
\t\t\t$timestamp = $indices['NIFTY 50']['as_of'];
\t\t} elseif ( ! empty( $indices['NIFTY 50']['time'] ) ) {
\t\t\t$timestamp = wp_date( 'j M Y, H:i', (int) $indices['NIFTY 50']['time'], new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST';
\t\t} elseif ( ! empty( $indices['SENSEX']['time'] ) ) {
\t\t\t$timestamp = wp_date( 'j M Y, H:i', (int) $indices['SENSEX']['time'], new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST';
\t\t} else {
\t\t\t$timestamp = function_exists( 'ipob_get_current_ist_time' ) ? ipob_get_current_ist_time() : ( wp_date( 'j M Y, H:i', current_time( 'timestamp' ), new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST' );
\t\t}
\t}

\t$is_open = function_exists( 'ipob_is_market_open' ) ? ipob_is_market_open( 'nse' ) : false;
\t$status  = $is_open ? 'Open' : 'Closed';

\t$nifty50_val = ( isset( $indices['NIFTY 50']['value'] ) && '—' !== $indices['NIFTY 50']['value'] && null !== $indices['NIFTY 50']['value'] )
\t\t? number_format( (float) $indices['NIFTY 50']['value'], 2 ) : '—';
\t$nifty50_pct = ( isset( $indices['NIFTY 50']['change_pct'] ) && null !== $indices['NIFTY 50']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['NIFTY 50']['change_pct'] ) : '';

\t$banknifty_val = ( isset( $indices['BANK NIFTY']['value'] ) && '—' !== $indices['BANK NIFTY']['value'] && null !== $indices['BANK NIFTY']['value'] )
\t\t? number_format( (float) $indices['BANK NIFTY']['value'], 2 ) : '—';
\t$banknifty_pct = ( isset( $indices['BANK NIFTY']['change_pct'] ) && null !== $indices['BANK NIFTY']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['BANK NIFTY']['change_pct'] ) : '';

\t$sensex_val = ( isset( $indices['SENSEX']['value'] ) && '—' !== $indices['SENSEX']['value'] && null !== $indices['SENSEX']['value'] )
\t\t? number_format( (float) $indices['SENSEX']['value'], 2 ) : '—';
\t$sensex_pct = ( isset( $indices['SENSEX']['change_pct'] ) && null !== $indices['SENSEX']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['SENSEX']['change_pct'] ) : '';

\t$vix_val = ( isset( $indices['INDIA VIX']['value'] ) && '—' !== $indices['INDIA VIX']['value'] && null !== $indices['INDIA VIX']['value'] )
\t\t? number_format( (float) $indices['INDIA VIX']['value'], 2 ) : '—';
\t$vix_pct = ( isset( $indices['INDIA VIX']['change_pct'] ) && null !== $indices['INDIA VIX']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['INDIA VIX']['change_pct'] ) : '';

\t$gold_val = ( isset( $indices['GOLD']['value'] ) && '—' !== $indices['GOLD']['value'] && null !== $indices['GOLD']['value'] )
\t\t? number_format( (float) $indices['GOLD']['value'], 2 ) : '—';
\t$gold_pct = ( isset( $indices['GOLD']['change_pct'] ) && null !== $indices['GOLD']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['GOLD']['change_pct'] ) : '';

\t$crude_val = ( isset( $indices['BRENT CRUDE']['value'] ) && '—' !== $indices['BRENT CRUDE']['value'] && null !== $indices['BRENT CRUDE']['value'] )
\t\t? number_format( (float) $indices['BRENT CRUDE']['value'], 2 ) : '—';
\t$crude_pct = ( isset( $indices['BRENT CRUDE']['change_pct'] ) && null !== $indices['BRENT CRUDE']['change_pct'] )
\t\t? sprintf( '%+.2f%%', (float) $indices['BRENT CRUDE']['change_pct'] ) : '';

\t$usdinr_val = ( isset( $indices['USDINR']['value'] ) && '—' !== $indices['USDINR']['value'] && null !== $indices['USDINR']['value'] )
\t\t? number_format( (float) $indices['USDINR']['value'], 2 ) : '—';

\treturn array(
\t\t'status'           => $status,
\t\t'source'           => $source,
\t\t'timestamp'        => $timestamp,
\t\t'usdinr'           => $usdinr_val,
\t\t'usdinr_asof'      => $indices['USDINR']['as_of'] ?? $timestamp,
\t\t'usdinr_source'    => $indices['USDINR']['source'] ?? $source,
\t\t'nifty50'          => $nifty50_val,
\t\t'nifty_chg'        => $nifty50_pct,
\t\t'nifty_asof'       => $indices['NIFTY 50']['as_of'] ?? $timestamp,
\t\t'nifty_source'     => $indices['NIFTY 50']['source'] ?? $source,
\t\t'banknifty'        => $banknifty_val,
\t\t'banknifty_chg'    => $banknifty_pct,
\t\t'banknifty_asof'   => $indices['BANK NIFTY']['as_of'] ?? $timestamp,
\t\t'banknifty_source' => $indices['BANK NIFTY']['source'] ?? $source,
\t\t'sensex'           => $sensex_val,
\t\t'sensex_chg'       => $sensex_pct,
\t\t'sensex_asof'      => $indices['SENSEX']['as_of'] ?? $timestamp,
\t\t'sensex_source'    => $indices['SENSEX']['source'] ?? $source,
\t\t'vix'              => $vix_val,
\t\t'vix_chg'          => $vix_pct,
\t\t'vix_asof'         => $indices['INDIA VIX']['as_of'] ?? $timestamp,
\t\t'vix_source'       => $indices['INDIA VIX']['source'] ?? $source,
\t\t'gold'             => $gold_val,
\t\t'gold_chg'         => $gold_pct,
\t\t'gold_asof'        => $indices['GOLD']['as_of'] ?? $timestamp,
\t\t'gold_source'      => $indices['GOLD']['source'] ?? $source,
\t\t'crude'            => $crude_val,
\t\t'crude_chg'        => $crude_pct,
\t\t'crude_asof'       => $indices['BRENT CRUDE']['as_of'] ?? $timestamp,
\t\t'crude_source'     => $indices['BRENT CRUDE']['source'] ?? $source,
\t);
}

"""

content = content[:s_idx] + new_func + content[e_idx:]
with open(path, "w", encoding="utf-8") as f:
    f.write(content)
print("Updated successfully via python script file")
