"""Apply Part 10 changes using exact string replacements."""

def update_functions():
    path = "wp-theme/ipobulletin-v4/functions.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    # 1. Update ipob_is_known_listed and ipob_issue_status
    if "function ipob_is_known_listed" not in c:
        known_listed_fn = """/**
 * N28 §10: Check if an entity is known to be already listed.
 * Listed companies must NEVER appear in Upcoming or with TBA dates.
 */
function ipob_is_known_listed( $name ) {
\t$name = trim( (string) $name );
\tif ( '' === $name ) {
\t\treturn false;
\t}
\t$key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $name ) : strtolower( $name );
\t$known = array(
\t\t'smc global',
\t\t'smc global securities',
\t\t'zetwerk',
\t\t'zetwerk manufacturing',
\t\t'zetwerk manufacturing businesses',
\t\t'sahajanand medical',
\t\t'sahajanand medical technologies',
\t);
\tforeach ( $known as $k ) {
\t\t$k_key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $k ) : $k;
\t\tif ( $key === $k_key || false !== strpos( $key, $k_key ) || false !== strpos( $k_key, $key ) ) {
\t\t\treturn true;
\t\t}
\t}
\tstatic $reg_keys = null;
\tif ( null === $reg_keys ) {
\t\t$reg_keys = array();
\t\t$path = dirname( dirname( __DIR__ ) ) . '/data/listed_register.json';
\t\tif ( file_exists( $path ) ) {
\t\t\t$raw = json_decode( file_get_contents( $path ), true );
\t\t\tif ( is_array( $raw ) && ! empty( $raw['companies'] ) ) {
\t\t\t\tforeach ( $raw['companies'] as $comp ) {
\t\t\t\t\t$cn = $comp['name'] ?? '';
\t\t\t\t\tif ( '' !== $cn ) {
\t\t\t\t\t\t$ck = function_exists( 'ipob_match_key' ) ? ipob_match_key( $cn ) : strtolower( $cn );
\t\t\t\t\t\tif ( '' !== $ck ) {
\t\t\t\t\t\t\t$reg_keys[ $ck ] = true;
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t}
\t}
\treturn isset( $reg_keys[ $key ] );
}

"""
        target = "function ipob_issue_status( $row ) {"
        assert target in c, "target for ipob_is_known_listed not found"
        c = c.replace(target, known_listed_fn + target, 1)

    # In ipob_issue_status, incorporate is_known_listed check
    old_issue_status = "\tif ( 'listed' === $raw || ( '' !== $listing && $listing <= $today ) ) {"
    new_issue_status = """\t$name    = (string) ( $row['name'] ?? '' );
\t$is_listed = ( 'listed' === $raw || ( '' !== $listing && $listing <= $today ) || ( function_exists( 'ipob_is_known_listed' ) && ipob_is_known_listed( $name ) ) );
\tif ( $is_listed ) {"""
    assert old_issue_status in c, "old_issue_status not found"
    c = c.replace(old_issue_status, new_issue_status, 1)

    # 2. Update ipob_is_excluded to match both directions of substring
    old_is_excluded = "\tif ( $key === $ex_key || false !== strpos( $name_lower, $ex_lower ) ) {"
    new_is_excluded = "\tif ( $key === $ex_key || false !== strpos( $name_lower, $ex_lower ) || false !== strpos( $ex_lower, $name_lower ) ) {"
    assert old_is_excluded in c, "old_is_excluded not found"
    c = c.replace(old_is_excluded, new_is_excluded, 1)

    # 3. Update ipob_editor_intro to strip "Currently open 0 Issues" and "No IPOs have an active bidding window today"
    old_pat = "\t\t'#<(?:p|div|section|li)[^>]*>(?:(?!<\\/(?:p|div|section|li)>).)*Active bidding today.*?</(?:p|div|section|li)>#is',"
    new_pat = """\t\t'#<(?:p|div|section|li)[^>]*>(?:(?!<\\/(?:p|div|section|li)>).)*(?:Active bidding today|active bidding window|Currently open\\s*\\d*\\s*Issues?).*?<\\/(?:p|div|section|li)>#is',
\t\t'#<(?:p|div|section|li)[^>]*>(?:(?!<\\/(?:p|div|section|li)>).)*Active bidding today.*?</(?:p|div|section|li)>#is',"""
    assert old_pat in c, "old_pat not found"
    c = c.replace(old_pat, new_pat, 1)

    # 4. Update ipob_cache_headers to max-age=600 (10 mins)
    c = c.replace("header( 'Cache-Control: public, max-age=900, stale-while-revalidate=60' );", "header( 'Cache-Control: public, max-age=600, stale-while-revalidate=60' );")

    with open(path, "w", encoding="utf-8") as f:
        f.write(c)
    print("functions.php updated for Part 10")

def update_page_upcoming():
    path = "wp-theme/ipobulletin-v4/page-upcoming-ipos.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    # Normalize CRLF for matching
    c_norm = c.replace("\r\n", "\n")

    old_loop = """// N26 §3: Separate scheduled upcoming IPOs (with open date) from unannounced pipeline
$scheduled_upcoming = array();
$pipeline_upcoming  = array();
foreach ( $all_issues as $r ) {
\tif ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
\tif ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
\t$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : 'Upcoming';
\tif ( 'Upcoming' !== $st ) {
\t\tcontinue;
\t}
\t// Pipeline issues: dateless or explicitly flagged
\tif ( ! empty( $r['pipeline'] ) || empty( $r['open_date'] ) ) {
\t\t$pipeline_upcoming[] = $r;
\t} else {
\t\t$scheduled_upcoming[] = $r;
\t}
}

if ( 'all' !== $board ) {
\t$scheduled_upcoming = array_values( array_filter( $scheduled_upcoming, function( $u ) use ( $board ) {
\t\treturn strtolower( $u['board'] ?? '' ) === $board;
\t} ) );
\t$pipeline_upcoming = array_values( array_filter( $pipeline_upcoming, function( $u ) use ( $board ) {
\t\treturn strtolower( $u['board'] ?? '' ) === $board;
\t} ) );
}

$upcoming_ipos = $scheduled_upcoming;"""

    new_loop = """// N28 §10: Unified list, strictly future open date, recomputed counters, listed never upcoming
$today = function_exists( 'current_time' ) ? current_time( 'Y-m-d' ) : gmdate( 'Y-m-d' );
$scheduled_upcoming = array();
$pipeline_upcoming  = array();

foreach ( $all_issues as $r ) {
\tif ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
\tif ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
\tif ( function_exists( 'ipob_is_known_listed' ) && ipob_is_known_listed( $r['name'] ) ) continue;

\t$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
\tif ( 'Listed' === $st || 'Recently listed' === $st || 'Open' === $st || 'Closed' === $st || 'Recently closed' === $st || 'Allotment out' === $st ) {
\t\tcontinue;
\t}

\t$open = substr( (string) ( $r['open_date'] ?? '' ), 0, 10 );
\t// Strictly future open date required for scheduled Upcoming table
\tif ( ! empty( $open ) && $open > $today && empty( $r['pipeline'] ) ) {
\t\t$scheduled_upcoming[] = $r;
\t} else {
\t\t$pipeline_upcoming[] = $r;
\t}
}

// Recompute counters for board segments
$count_all = count( $scheduled_upcoming );
$count_mainboard = count( array_filter( $scheduled_upcoming, function( $u ) {
\treturn 'mainboard' === strtolower( $u['board'] ?? 'mainboard' );
} ) );
$count_sme = count( array_filter( $scheduled_upcoming, function( $u ) {
\treturn 'sme' === strtolower( $u['board'] ?? '' );
} ) );

if ( 'all' !== $board ) {
\t$scheduled_upcoming = array_values( array_filter( $scheduled_upcoming, function( $u ) use ( $board ) {
\t\t$b = strtolower( $u['board'] ?? 'mainboard' );
\t\treturn $b === $board;
\t} ) );
\t$pipeline_upcoming = array_values( array_filter( $pipeline_upcoming, function( $u ) use ( $board ) {
\t\t$b = strtolower( $u['board'] ?? 'mainboard' );
\t\treturn $b === $board;
\t} ) );
}

$upcoming_ipos = $scheduled_upcoming;"""

    assert old_loop in c_norm, "old_loop not found in page-upcoming-ipos.php"
    c_norm = c_norm.replace(old_loop, new_loop, 1)

    old_nav = """\t<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
\t\t<nav class="sub-nav-bar" style="margin:0; padding:0; background:transparent;" aria-label="Filter by segment">
\t\t\t<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip <?php echo 'all' === $board ? 'active' : ''; ?>">All Segments</a>
\t\t\t<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=mainboard' ) ); ?>" class="sub-nav-chip <?php echo 'mainboard' === $board ? 'active' : ''; ?>">Mainboard</a>
\t\t\t<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=sme' ) ); ?>" class="sub-nav-chip <?php echo 'sme' === $board ? 'active' : ''; ?>">SME Segment</a>
\t\t</nav>"""

    new_nav = """\t<div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:16px;">
\t\t<nav class="sub-nav-bar" style="margin:0; padding:0; background:transparent;" aria-label="Filter by segment">
\t\t\t<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip <?php echo 'all' === $board ? 'active' : ''; ?>">All Segments (<?php echo (int) $count_all; ?>)</a>
\t\t\t<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=mainboard' ) ); ?>" class="sub-nav-chip <?php echo 'mainboard' === $board ? 'active' : ''; ?>">Mainboard (<?php echo (int) $count_mainboard; ?>)</a>
\t\t\t<a href="<?php echo esc_url( home_url( '/upcoming-ipos/?board=sme' ) ); ?>" class="sub-nav-chip <?php echo 'sme' === $board ? 'active' : ''; ?>">SME Segment (<?php echo (int) $count_sme; ?>)</a>
\t\t</nav>"""

    assert old_nav in c_norm, "old_nav not found in page-upcoming-ipos.php"
    c_norm = c_norm.replace(old_nav, new_nav, 1)

    old_empty = """\t\t\t\t\t<tr>
\t\t\t\t\t\t<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
\t\t\t\t\t\t\tOfficial primary issue calendar currently updating. Check back shortly.
\t\t\t\t\t\t</td>
\t\t\t\t\t</tr>"""

    new_empty = """\t\t\t\t\t<tr>
\t\t\t\t\t\t<td colspan="6" style="text-align:center; padding:24px; color:var(--text-muted);">
\t\t\t\t\t\t\tNo upcoming public issues are currently scheduled for bidding in this segment.
\t\t\t\t\t\t</td>
\t\t\t\t\t</tr>"""

    assert old_empty in c_norm, "old_empty not found in page-upcoming-ipos.php"
    c_norm = c_norm.replace(old_empty, new_empty, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("page-upcoming-ipos.php updated for Part 10")

def update_page_calendar():
    path = "wp-theme/ipobulletin-v4/page-ipo-calendar.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    c_norm = c.replace("\r\n", "\n")

    old_empty = """\t\tif ( empty( $rows ) ) {
\t\t\techo '<p class="post-meta-date">No issues in this category right now.</p>';
\t\t\treturn;
\t\t}"""

    new_empty = """\t\tif ( empty( $rows ) ) {
\t\t\t$ist_date = function_exists( 'date_i18n' ) ? date_i18n( 'j M Y' ) : gmdate( 'j M Y' );
\t\t\tif ( isset( $GLOBALS['current_calendar_key'] ) && 'open' === $GLOBALS['current_calendar_key'] ) {
\t\t\t\techo '<p class="post-meta-date" style="padding:12px 14px; background:var(--bg-surface); border:1px solid var(--border-light); border-radius:8px;">No IPOs have an active bidding window today (' . esc_html( $ist_date ) . ').</p>';
\t\t\t} else {
\t\t\t\techo '<p class="post-meta-date">No issues in this category right now.</p>';
\t\t\t}
\t\t\treturn;
\t\t}"""

    assert old_empty in c_norm, "old_empty not found in page-ipo-calendar.php"
    c_norm = c_norm.replace(old_empty, new_empty, 1)

    old_loop_hdr = """\t<?php foreach ( array( 'open', 'awaiting', 'listed', 'upcoming' ) as $key ) : ?>
\t\t<?php $rows = $buckets[ $key ]; ?>
\t\t<?php $tile = $tiles[ $key ]; ?>"""

    new_loop_hdr = """\t<?php foreach ( array( 'open', 'awaiting', 'listed', 'upcoming' ) as $key ) : ?>
\t\t<?php $GLOBALS['current_calendar_key'] = $key; ?>
\t\t<?php $rows = $buckets[ $key ]; ?>
\t\t<?php $tile = $tiles[ $key ]; ?>"""

    assert old_loop_hdr in c_norm, "old_loop_hdr not found in page-ipo-calendar.php"
    c_norm = c_norm.replace(old_loop_hdr, new_loop_hdr, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("page-ipo-calendar.php updated for Part 10")

def update_page_open():
    path = "wp-theme/ipobulletin-v4/page-open-ipos.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    c_norm = c.replace("\r\n", "\n")

    old_empty = """\t\t\t\t\t<tr>
\t\t\t\t\t\t<td colspan="7" style="text-align:center; padding:24px; color:var(--text-muted);">
\t\t\t\t\t\t\tNo public issues are actively open for bidding today.
\t\t\t\t\t\t</td>
\t\t\t\t\t</tr>"""

    new_empty = """\t\t\t\t\t<tr>
\t\t\t\t\t\t<td colspan="7" style="text-align:center; padding:24px; color:var(--text-muted);">
\t\t\t\t\t\t\tNo IPOs have an active bidding window today (<?php echo esc_html( function_exists( 'date_i18n' ) ? date_i18n( 'j M Y' ) : gmdate( 'j M Y' ) ); ?>).
\t\t\t\t\t\t</td>
\t\t\t\t\t</tr>"""

    assert old_empty in c_norm, "old_empty not found in page-open-ipos.php"
    c_norm = c_norm.replace(old_empty, new_empty, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("page-open-ipos.php updated for Part 10")

def update_ipob_data():
    path = "wp-plugin/ipob-data/ipob-data.php"
    with open(path, "r", encoding="utf-8") as f:
        c = f.read()

    c_norm = c.replace("\r\n", "\n")

    c_norm = c_norm.replace("Version: 1.2.1", "Version: 1.2.2")
    c_norm = c_norm.replace("const IPOB_DATA_VERSION     = '1.2.0';", "const IPOB_DATA_VERSION     = '1.2.2';")

    old_store = """\t\t\t\t$clean['updated_at'] = gmdate( 'c' );
\t\t\t\tupdate_option( IPOB_DATA_OPTION, $clean, false );   // non-autoloaded
\t\t\t\tipob_data_append_gmp_history( $clean );                // day-wise GMP history for the hub charts
\t\t\tipob_data_sync_hubs( $clean );                       // hubs refresh with the data"""

    new_store = """\t\t\t\t$clean['updated_at'] = gmdate( 'c' );
\t\t\t\tupdate_option( IPOB_DATA_OPTION, $clean, false );   // non-autoloaded
\t\t\t\tipob_data_append_gmp_history( $clean );                // day-wise GMP history for the hub charts
\t\t\t\tipob_data_sync_hubs( $clean );                       // hubs refresh with the data

\t\t\t\t// N28 §10: Purge page cache after data push so stale dates and counts are never served
\t\t\t\tdo_action( 'ipob_data_pushed', $clean );
\t\t\t\tif ( function_exists( 'do_action' ) ) {
\t\t\t\t\tdo_action( 'litespeed_purge_all' );
\t\t\t\t\t$cache_pages = array( '/', '/open-ipos/', '/upcoming-ipos/', '/ipo-calendar/', '/listed-ipos/', '/recently-closed-ipos/' );
\t\t\t\t\tforeach ( $cache_pages as $cp ) {
\t\t\t\t\t\t$url = function_exists( 'home_url' ) ? home_url( $cp ) : $cp;
\t\t\t\t\t\tdo_action( 'litespeed_purge_url', $url );
\t\t\t\t\t}
\t\t\t\t}"""

    assert old_store in c_norm, "old_store not found in ipob-data.php"
    c_norm = c_norm.replace(old_store, new_store, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("ipob-data.php updated for Part 10")

if __name__ == "__main__":
    update_functions()
    update_page_upcoming()
    update_page_calendar()
    update_page_open()
    update_ipob_data()
