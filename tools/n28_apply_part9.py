"""Apply Part 9 changes to front-page.php and style.css."""
import re

def update_front_page():
    path = "wp-theme/ipobulletin-v4/front-page.php"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update data query at the top
    old_query_pattern = r"// Live open IPOs query.*?\$upcoming_ipos = array_slice\( \$upcoming_ipos, 0, 6 \);"
    new_query = """// Live open & upcoming IPOs query from unified single source (N28 §9)
$all_issues = function_exists( 'ipob_all_issues' ) ? ipob_all_issues() : array();
$open_ipos = array();
$upcoming_ipos = array();
$seen_open = array();
$seen_upcoming = array();

foreach ( $all_issues as $r ) {
\tif ( ! is_array( $r ) || empty( $r['name'] ) ) continue;
\tif ( function_exists( 'ipob_is_excluded' ) && ipob_is_excluded( $r['name'] ) ) continue;
\t$st = function_exists( 'ipob_issue_status' ) ? ipob_issue_status( $r ) : '';
\t$key = strtolower( trim( $r['slug'] ?? $r['name'] ) );
\tif ( 'Open' === $st ) {
\t\tif ( ! isset( $seen_open[ $key ] ) ) {
\t\t\t$seen_open[ $key ] = true;
\t\t\t$r['home_status_label'] = 'Open';
\t\t\t$r['home_status_slug']  = 'open';
\t\t\t$open_ipos[] = $r;
\t\t}
\t} elseif ( 'Upcoming' === $st ) {
\t\tif ( ! isset( $seen_upcoming[ $key ] ) ) {
\t\t\t$seen_upcoming[ $key ] = true;
\t\t\t$r['home_status_label'] = 'Opening soon';
\t\t\t$r['home_status_slug']  = 'opening-soon';
\t\t\t$upcoming_ipos[] = $r;
\t\t}
\t}
}

// Sort upcoming issues by soonest open_date ascending
usort( $upcoming_ipos, function( $a, $b ) {
\t$da = ! empty( $a['open_date'] ) ? $a['open_date'] : '9999-99-99';
\t$db = ! empty( $b['open_date'] ) ? $b['open_date'] : '9999-99-99';
\treturn strcmp( $da, $db );
} );

// Real pipeline count: total tracked open + upcoming issues
$pipeline_active_count = count( $open_ipos ) + count( $upcoming_ipos );

// Build display cards for "Current Open Public Issues"
// Minimum 4 cards: open cards first; if < 4, fill remaining slots with soonest upcoming under "Opening soon"
$display_cards = array();
foreach ( $open_ipos as $o ) {
\t$display_cards[] = $o;
}
if ( count( $display_cards ) < 4 ) {
\t$needed = 4 - count( $display_cards );
\tforeach ( $upcoming_ipos as $u ) {
\t\tif ( $needed <= 0 ) break;
\t\t$display_cards[] = $u;
\t\t$needed--;
\t}
}

$has_more_than_8 = count( $display_cards ) > 8;
$home_open_cards = array_slice( $display_cards, 0, 8 );"""

    content, n = re.subn(old_query_pattern, new_query, content, flags=re.DOTALL)
    assert n == 1, f"Failed to replace query block: count was {n}"

    # 2. Update pipeline count tile in quick-stat-row
    old_tile = r'<span class="quick-stat-val tnum"><\?php echo esc_html\( count\( \$upcoming_ipos \) \+ count\( \$open_ipos \) \); \?> Issues Tracked</span>'
    new_tile = '<span class="quick-stat-val tnum"><?php echo esc_html( (int) $pipeline_active_count ); ?> Issues Tracked</span>'
    content, n = re.subn(old_tile, new_tile, content)
    assert n == 1, f"Failed to replace pipeline tile: count was {n}"

    # 3. Update the OPEN IPOS SECTION
    old_sec_pattern = r'<!-- OPEN IPOS SECTION -->.*?<!-- UPCOMING IPOS TABLE PREVIEW -->'
    new_sec = """<!-- OPEN IPOS SECTION (N28 §9: Compact 4-col desktop, 2 tablet, 1 phone; min 4 cards, max 8 + view all) -->
\t<section style="margin-top:20px;">
\t\t<div class="section-title-row">
\t\t\t<h2 class="section-title">🟢 Current Open Public Issues</h2>
\t\t\t<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="see-all-link">View All Open IPOs →</a>
\t\t</div>

\t\t<?php if ( ! empty( $home_open_cards ) ) : ?>
\t\t<div class="home-open-card-grid">
\t\t\t<?php foreach ( $home_open_cards as $ipo ) : ?>
\t\t\t<?php
\t\t\t$board_label = 'sme' === strtolower( (string) ( $ipo['board'] ?? '' ) ) ? 'SME' : 'Mainboard';
\t\t\t$status_label = $ipo['home_status_label'] ?? 'Open';
\t\t\t$status_slug  = $ipo['home_status_slug'] ?? 'open';
\t\t\t$price_band   = ! empty( $ipo['price_band'] ) ? $ipo['price_band'] : 'TBA';
\t\t\t$lot_text     = function_exists( 'ipob_lot_text' ) ? ipob_lot_text( $ipo['lot_size'] ?? '' ) : ( ! empty( $ipo['lot_size'] ) ? ( $ipo['lot_size'] . ' Shares' ) : '—' );
\t\t\t$d_open       = function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['open_date'] ?? '' ) : '';
\t\t\t$d_close      = function_exists( 'ipob_short_date' ) ? ipob_short_date( $ipo['close_date'] ?? '' ) : '';
\t\t\tif ( $d_open && $d_close ) {
\t\t\t\t$dates_display = $d_open . ' – ' . $d_close;
\t\t\t} elseif ( $d_open ) {
\t\t\t\t$dates_display = 'Opens ' . $d_open;
\t\t\t} elseif ( ! empty( $ipo['dates'] ) ) {
\t\t\t\t$dates_display = $ipo['dates'];
\t\t\t} else {
\t\t\t\t$dates_display = 'To be announced';
\t\t\t}
\t\t\t$gmp_display = function_exists( 'ipob_gmp_display' ) ? ipob_gmp_display( $ipo['gmp'] ?? null ) : ( ( ! empty( $ipo['gmp'] ) && '—' !== $ipo['gmp'] ) ? $ipo['gmp'] : 'No quote yet' );
\t\t\t$hub_url = $ipo['hub_url'] ?? ( function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $ipo['name'] ?? '', $ipo['slug'] ?? '' ) : home_url( '/open-ipos/' ) );
\t\t\t?>
\t\t\t<div class="home-open-card">
\t\t\t\t<div class="home-open-card-header">
\t\t\t\t\t<h3 class="home-open-card-name"><?php echo function_exists( 'ipob_hub_link_html' ) ? ipob_hub_link_html( $ipo['name'] ?? '', $ipo['slug'] ?? '' ) : esc_html( $ipo['name'] ?? '' ); ?></h3>
\t\t\t\t\t<div class="home-open-chips">
\t\t\t\t\t\t<span class="badge-board <?php echo esc_attr( strtolower( $board_label ) ); ?>">
\t\t\t\t\t\t\t<?php echo esc_html( $board_label ); ?>
\t\t\t\t\t\t</span>
\t\t\t\t\t\t<span class="ipob-status-pill ipob-status-<?php echo esc_attr( $status_slug ); ?>" data-status="<?php echo esc_attr( strtolower( $status_label ) ); ?>">
\t\t\t\t\t\t\t<?php echo esc_html( $status_label ); ?>
\t\t\t\t\t\t</span>
\t\t\t\t\t</div>
\t\t\t\t</div>
\t\t\t\t<div class="home-open-card-metrics">
\t\t\t\t\t<div class="home-open-metric">
\t\t\t\t\t\t<span class="metric-label">Price Band</span>
\t\t\t\t\t\t<span class="metric-val tnum"><?php echo esc_html( $price_band ); ?></span>
\t\t\t\t\t</div>
\t\t\t\t\t<div class="home-open-metric">
\t\t\t\t\t\t<span class="metric-label">Lot Size</span>
\t\t\t\t\t\t<span class="metric-val tnum"><?php echo esc_html( $lot_text ); ?></span>
\t\t\t\t\t</div>
\t\t\t\t\t<div class="home-open-metric">
\t\t\t\t\t\t<span class="metric-label">Dates</span>
\t\t\t\t\t\t<span class="metric-val tnum"><?php echo esc_html( $dates_display ); ?></span>
\t\t\t\t\t</div>
\t\t\t\t\t<div class="home-open-metric">
\t\t\t\t\t\t<span class="metric-label">GMP (unofficial)</span>
\t\t\t\t\t\t<span class="metric-val tnum gmp-val-text"><?php echo esc_html( $gmp_display ); ?></span>
\t\t\t\t\t</div>
\t\t\t\t</div>
\t\t\t\t<a class="home-open-card-link" href="<?php echo esc_url( $hub_url ); ?>">View issue details →</a>
\t\t\t</div>
\t\t\t<?php endforeach; ?>
\t\t</div>
\t\t<?php if ( $has_more_than_8 ) : ?>
\t\t<div style="text-align:center; margin-top:16px;">
\t\t\t<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="see-all-link" style="font-weight:700;">View all open IPOs →</a>
\t\t</div>
\t\t<?php endif; ?>
\t\t<?php else : ?>
\t\t<div class="empty-state-box">
\t\t\t<div class="empty-state-icon">📋</div>
\t\t\t<p>No IPOs have an active bidding window today (<?php echo esc_html( date_i18n( 'j M Y' ) ); ?>).</p>
\t\t\t<p style="font-size:13px; margin-top:4px;"><a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" style="color:var(--brand-accent); text-decoration:underline;">Check upcoming issues opening next week →</a></p>
\t\t</div>
\t\t<?php endif; ?>
\t</section>

\t<!-- UPCOMING IPOS TABLE PREVIEW -->"""

    content, n = re.subn(old_sec_pattern, new_sec, content, flags=re.DOTALL)
    assert n == 1, f"Failed to replace section: count was {n}"

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("front-page.php updated successfully")

def update_style():
    path = "wp-theme/ipobulletin-v4/style.css"
    with open(path, "r", encoding="utf-8") as f:
        css = f.read()

    extra_css = """
/* N28 §9: Home page compact Open Public Issues cards (4-col desktop, 2-col tablet, 1-col phone) */
.home-open-card-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}
@media (min-width: 600px) {
  .home-open-card-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (min-width: 1024px) {
  .home-open-card-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.home-open-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm, 8px);
  padding: 14px;
  box-shadow: var(--shadow-subtle);
  transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.home-open-card:hover {
  border-color: var(--brand-accent);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}
.home-open-card-header {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 10px;
}
.home-open-card-name {
  font-family: var(--font-headline);
  font-size: 15px;
  font-weight: 700;
  line-height: 1.3;
  margin: 0;
}
.home-open-card-name a {
  color: var(--text-main);
  text-decoration: none;
}
.home-open-card-name a:hover {
  color: var(--brand-accent);
}
.home-open-chips {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.home-open-card-metrics {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  background: var(--bg-page);
  padding: 10px;
  border-radius: 6px;
  margin-bottom: 10px;
}
.home-open-metric {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.home-open-metric .metric-label {
  font-size: 10px;
  text-transform: uppercase;
  color: var(--text-muted);
  font-weight: 600;
}
.home-open-metric .metric-val {
  font-size: 13px;
  font-weight: 700;
  color: var(--text-main);
}
.home-open-metric .gmp-val-text {
  color: var(--color-gain, #047857);
}
.home-open-card-link {
  font-size: 12px;
  font-weight: 600;
  color: var(--brand-accent);
  text-decoration: none;
  margin-top: auto;
}
.home-open-card-link:hover {
  text-decoration: underline;
}

.ipob-status-pill[data-status="opening soon"],
.ipob-status-pill.ipob-status-opening-soon {
  background: rgba(59, 130, 246, 0.12);
  color: #1d4ed8;
  border: 1px solid rgba(59, 130, 246, 0.35);
}
"""
    if ".home-open-card-grid" not in css:
        css += extra_css
        with open(path, "w", encoding="utf-8") as f:
            f.write(css)
        print("style.css updated successfully")
    else:
        print(".home-open-card-grid already present in style.css")

if __name__ == "__main__":
    update_front_page()
    update_style()
