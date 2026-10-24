import re

path = r'C:\Users\Raj K Verma\.gemini\antigravity\scratch\ipobulletin-automation\wp-theme\ipobulletin-v4\inc\class-ipo-data.php'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

target = """\t/** Merged snapshot combining calendar feeds, live GMP, and official exchange data. */
\tpublic static function get_merged_snapshot() {
\t\t$cached = get_transient( 'ipob_merged_snapshot' );
\t\tif ( false !== $cached && is_array( $cached ) ) return $cached;

\t\t$gmp_list  = self::get_gmp_data();"""

replacement = """\t/** Merged snapshot combining calendar feeds, live GMP, and official exchange data. */
\tpublic static function get_merged_snapshot() {
\t\t$cached = get_transient( 'ipob_merged_snapshot' );
\t\tif ( false !== $cached && is_array( $cached ) ) return $cached;

\t\t// Primary API Source: Read from official site-bundle (api.ipobulletin.com)
\t\t$bundle = self::get_site_bundle();
\t\tif ( ! empty( $bundle ) && ( ! empty( $bundle['gmp'] ) || ! empty( $bundle['upcoming'] ) || ! empty( $bundle['open'] ) ) ) {
\t\t\t$merged = array();
\t\t\t$seen = array();
\t\t\t$items = array();
\t\t\tif ( ! empty( $bundle['open'] ) && is_array( $bundle['open'] ) ) {
\t\t\t\tforeach ( $bundle['open'] as $it ) { $it['status'] = 'open'; $items[] = $it; }
\t\t\t}
\t\t\tif ( ! empty( $bundle['upcoming'] ) && is_array( $bundle['upcoming'] ) ) {
\t\t\t\tforeach ( $bundle['upcoming'] as $it ) { $it['status'] = 'upcoming'; $items[] = $it; }
\t\t\t}
\t\t\tif ( ! empty( $bundle['gmp'] ) && is_array( $bundle['gmp'] ) ) {
\t\t\t\tforeach ( $bundle['gmp'] as $it ) {
\t\t\t\t\tif ( ! empty( $it['status'] ) && in_array( strtolower( $it['status'] ), array( 'open', 'upcoming' ), true ) ) {
\t\t\t\t\t\t$items[] = $it;
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t\tforeach ( $items as $it ) {
\t\t\t\t$name = $it['name'] ?? $it['ipo_name'] ?? 'Unnamed IPO';
\t\t\t\t$norm = self::normalize_name( $name );
\t\t\t\tif ( isset( $seen[ $norm ] ) || self::is_already_listed( $name, $it['symbol'] ?? '' ) ) continue;
\t\t\t\t$seen[ $norm ] = true;
\t\t\t\t$low  = $it['price_band_low'] ?? null;
\t\t\t\t$high = $it['price_band_high'] ?? null;
\t\t\t\t$band = $it['price_band'] ?? ( ( $low && $high ) ? "₹$low–₹$high" : ( $high ? "₹$high" : '' ) );
\t\t\t\t$merged[] = array(
\t\t\t\t\t'name'         => $name,
\t\t\t\t\t'symbol'       => strtoupper( $it['nse_symbol'] ?? $it['symbol'] ?? '' ),
\t\t\t\t\t'slug'         => $it['slug'] ?? sanitize_title( $name ),
\t\t\t\t\t'board'        => strtolower( $it['issue_type'] ?? $it['board'] ?? 'mainboard' ),
\t\t\t\t\t'status'       => strtolower( $it['status'] ?? 'upcoming' ),
\t\t\t\t\t'price_band'   => $band,
\t\t\t\t\t'issue_size'   => $it['issue_size'] ?? '',
\t\t\t\t\t'open_date'    => $it['open_date'] ?? '',
\t\t\t\t\t'close_date'   => $it['close_date'] ?? '',
\t\t\t\t\t'listing_date' => $it['listing_date'] ?? '',
\t\t\t\t\t'gmp'          => $it['gmp'] ?? null,
\t\t\t\t\t'gmp_percent'  => $it['gmp_pct'] ?? $it['gmp_percent'] ?? null,
\t\t\t\t\t'gmp_source'   => 'IPO Bulletin API',
\t\t\t\t\t'gmp_updated'  => $it['last_updated'] ?? null,
\t\t\t\t\t'subscription' => $it['subscribed_times'] ?? $it['subscription'] ?? null,
\t\t\t\t);
\t\t\t}
\t\t\tif ( ! empty( $merged ) ) {
\t\t\t\tset_transient( 'ipob_merged_snapshot', $merged, 15 * MINUTE_IN_SECONDS );
\t\t\t\tset_transient( 'ipob_merged_snapshot_stale', $merged, WEEK_IN_SECONDS );
\t\t\t\treturn $merged;
\t\t\t}
\t\t}

\t\t$gmp_list  = self::get_gmp_data();"""

code_norm = code.replace('\r\n', '\n')
target_norm = target.replace('\r\n', '\n')
repl_norm = replacement.replace('\r\n', '\n')

if target_norm in code_norm:
    code_norm = code_norm.replace(target_norm, repl_norm, 1)
    with open(path, 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(code_norm.replace('\n', '\r\n'))
    print("class-ipo-data.php updated successfully!")
else:
    print("Target NOT found in class-ipo-data.php")
