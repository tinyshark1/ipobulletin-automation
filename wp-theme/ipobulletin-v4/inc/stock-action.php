<?php
/**
 * Stock Action — a Moneycontrol-style multi-panel board:
 *   Row 1: Top Gainers/Losers · 52 Week High/Low · Technical Trends
 *   Row 2: Only Buyers/Sellers · Price/Volume Shockers · Intraday Large Deals · Long/Short Buildup
 *
 * Two panels run on real data (via the same Yahoo Finance approach used
 * elsewhere in this theme, over the shared Nifty 50 basket — see
 * ipob_get_nifty50_basket() in inc/live-indices.php). The rest need NSE's
 * F&O / market-deals data specifically (open interest, block/bulk deals,
 * buy-vs-sell order flow) — there is no free, reliable public feed for
 * this anywhere; Moneycontrol and similar sites pay a licensed data
 * vendor for exactly this. Those panels render as clearly labelled
 * "live data required" placeholders rather than faked numbers, so the
 * board still looks and behaves like the real thing and can be wired up
 * later if you add a paid feed.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/**
 * Stocks closest to their 52-week high and their 52-week low, computed
 * from the shared basket. Cached 30 minutes with a 1-day stale fallback.
 */
function ipob_get_52week_movers() {
	$cached = get_transient( 'ipob_52week_movers' );
	if ( false !== $cached ) return $cached;

	$basket = ipob_get_nifty50_basket();
	$rows   = array();
	foreach ( $basket as $symbol ) {
		$q = ipob_fetch_yahoo_52week( $symbol . '.NS' );
		if ( $q && $q['high52'] > 0 ) {
			$rows[] = array(
				'symbol'        => $symbol,
				'price'         => $q['price'],
				'change_pct'    => $q['change_pct'],
				'high52'        => $q['high52'],
				'low52'         => $q['low52'],
				'pct_from_high' => ( ( $q['price'] - $q['high52'] ) / $q['high52'] ) * 100, // negative or 0
				'pct_from_low'  => ( ( $q['price'] - $q['low52'] ) / $q['low52'] ) * 100,   // positive or 0
			);
		}
	}
	if ( empty( $rows ) ) {
		$stale = get_transient( 'ipob_52week_movers_stale' );
		return $stale ? $stale : array( 'near_high' => array(), 'near_low' => array() );
	}

	$by_high = $rows;
	usort( $by_high, function( $a, $b ) { return $b['pct_from_high'] <=> $a['pct_from_high']; } ); // closest to 0 first
	$by_low = $rows;
	usort( $by_low, function( $a, $b ) { return $a['pct_from_low'] <=> $b['pct_from_low']; } ); // closest to 0 first

	$out = array(
		'near_high' => array_slice( $by_high, 0, 8 ),
		'near_low'  => array_slice( $by_low, 0, 8 ),
	);

	set_transient( 'ipob_52week_movers', $out, 12 * 12 * HOUR_IN_SECONDS );
	set_transient( 'ipob_52week_movers_stale', $out, DAY_IN_SECONDS );
	return $out;
}

/** One row of the Top Gainers/Losers table (reuses market-movers row shape). */
function ipob_render_sa_movers_rows( $rows ) {
	if ( empty( $rows ) ) {
		echo '<tr><td colspan="3" class="sa-no-record">' . esc_html__( 'No record found', 'ipo-bulletin' ) . '</td></tr>';
		return;
	}
	foreach ( $rows as $row ) {
		$symbol = $row['symbol'] ?? '—';
		$ltp    = $row['ltp'] ?? null;
		$chg    = $row['perChange'] ?? null;
		$up     = $chg !== null && (float) $chg >= 0;
		?>
		<tr>
			<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $symbol ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>"><?php echo esc_html( $symbol ); ?> <span class="news-dot">📰</span></td>
			<td class="num">₹<?php echo esc_html( number_format( (float) $ltp, 2 ) ); ?></td>
			<td class="num <?php echo $up ? 'up' : 'down'; ?>"><?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( (float) $chg ), 2 ) ); ?>%</td>
		</tr>
		<?php
	}
}

/** One row of the 52-Week High/Low table. */
function ipob_render_sa_52week_rows( $rows, $mode ) {
	if ( empty( $rows ) ) {
		echo '<tr><td colspan="3" class="sa-no-record">' . esc_html__( 'No record found', 'ipo-bulletin' ) . '</td></tr>';
		return;
	}
	foreach ( $rows as $row ) {
		$level = $mode === 'high' ? $row['high52'] : $row['low52'];
		$up    = $row['change_pct'] >= 0;
		?>
		<tr>
			<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $row['symbol'] ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>"><?php echo esc_html( $row['symbol'] ); ?> <span class="news-dot">📰</span></td>
			<td class="num">₹<?php echo esc_html( number_format( (float) $level, 2 ) ); ?></td>
			<td class="num <?php echo $up ? 'up' : 'down'; ?>"><?php echo $up ? '▲' : '▼'; ?> <?php echo esc_html( number_format( abs( $row['change_pct'] ), 2 ) ); ?>%</td>
		</tr>
		<?php
	}
}

/** A placeholder panel body for boards that need a live F&O/deals feed we don't have. */
function ipob_render_sa_unavailable( $note ) {
	?>
	<div class="sa-unavailable">
		<span class="sa-unavailable-icon">🔒</span>
		<p><?php echo esc_html( $note ); ?></p>
	</div>
	<?php
}

/** Renders one panel: a header, its own tab row (if 2 tabs), and tab bodies. */
function ipob_render_sa_panel( $panel_id, $title, $tabs ) {
	// $tabs: array of [ 'key' => ..., 'label' => ..., 'render' => callable, 'locked' => bool ]
	?>
	<div class="sa-panel">
		<div class="sa-panel-tabs" role="group">
			<?php $first = true; foreach ( $tabs as $tab ) : ?>
				<button class="sa-tab-btn <?php echo $first ? 'active' : ''; ?> <?php echo ! empty( $tab['locked'] ) ? 'sa-tab-locked' : ''; ?>"
					data-sa-panel="<?php echo esc_attr( $panel_id ); ?>"
					data-sa-tab="<?php echo esc_attr( $tab['key'] ); ?>">
					<?php echo esc_html( $tab['label'] ); ?>
				</button>
			<?php $first = false; endforeach; ?>
		</div>
		<?php $first = true; foreach ( $tabs as $tab ) : ?>
			<div class="sa-tab-body" data-sa-panel-body="<?php echo esc_attr( $panel_id ); ?>" data-sa-tab-body="<?php echo esc_attr( $tab['key'] ); ?>" <?php echo $first ? '' : 'style="display:none;"'; ?>>
				<?php if ( ! empty( $tab['locked'] ) ) : ?>
					<?php ipob_render_sa_unavailable( $tab['note'] ); ?>
				<?php else : ?>
					<table class="sa-table">
						<thead>
							<tr>
								<th><?php esc_html_e( 'Company', 'ipo-bulletin' ); ?></th>
								<th><?php echo esc_html( $tab['col2'] ?? __( 'Current', 'ipo-bulletin' ) ); ?></th>
								<th><?php esc_html_e( 'Change', 'ipo-bulletin' ); ?></th>
							</tr>
						</thead>
						<tbody>
							<?php call_user_func( $tab['render'] ); ?>
						</tbody>
					</table>
				<?php endif; ?>
			</div>
		<?php $first = false; endforeach; ?>
	</div>
	<?php
}

/** Fetch a small set of key Indian indices for the Stock Action "Indices" panel — real data via Yahoo. */
function ipob_get_key_indices() {
	$cached = get_transient( 'ipob_sa_key_indices' );
	if ( false !== $cached ) return $cached;

	$symbols = array(
		'NIFTY 50'    => '^NSEI',
		'SENSEX'      => '^BSESN',
		'NIFTY BANK'  => '^NSEBANK',
		'INDIA VIX'   => '^INDIAVIX',
	);
	$out = array();
	foreach ( $symbols as $label => $symbol ) {
		$q = function_exists( 'ipob_fetch_yahoo_quote' ) ? ipob_fetch_yahoo_quote( $symbol ) : null;
		if ( $q ) {
			$out[] = array( 'name' => $label, 'ltp' => $q['value'], 'perChange' => $q['change_pct'] );
		}
	}
	set_transient( 'ipob_sa_key_indices', $out, 12 * 12 * HOUR_IN_SECONDS );
	return $out;
}

/** Render index rows in the same 3-column format as the movers tables (reused by the Indices panel). */
function ipob_render_sa_index_rows( $rows ) {
	if ( empty( $rows ) ) {
		echo '<tr><td colspan="3" class="sa-empty">' . esc_html__( 'Index data unavailable right now.', 'ipo-bulletin' ) . '</td></tr>';
		return;
	}
	foreach ( $rows as $r ) {
		$up = $r['perChange'] >= 0;
		echo '<tr><td class="sa-name">' . esc_html( $r['name'] ) . '</td><td class="num">' . esc_html( number_format( $r['ltp'], 2 ) ) . '</td><td class="num ' . ( $up ? 'up' : 'down' ) . '">' . ( $up ? '▲' : '▼' ) . ' ' . esc_html( number_format( abs( $r['perChange'] ), 2 ) ) . '%</td></tr>';
	}
}

/** Render the full Stock Action board — used on front-page.php */
function ipob_render_stock_action_section() {
	$movers   = ipob_get_market_movers();
	$fiftytwo = ipob_get_52week_movers();
	$indices  = ipob_get_key_indices();
	?>
	<section class="stock-action-section">
		<div class="section-head sa-head">
			<h2><?php esc_html_e( 'Stock action', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'Approximated from a Nifty 50 basket · not full-exchange NSE data', 'ipo-bulletin' ); ?></span>
		</div>

		<div class="sa-grid sa-grid-row1">
			<?php
			ipob_render_sa_panel( 'gl', __( 'Gainers / Losers', 'ipo-bulletin' ), array(
				array( 'key' => 'gainers', 'label' => __( 'Top Gainers', 'ipo-bulletin' ), 'render' => function() use ( $movers ) { ipob_render_sa_movers_rows( $movers['gainers'] ?? array() ); }, 'col2' => __( 'Current', 'ipo-bulletin' ) ),
				array( 'key' => 'losers', 'label' => __( 'Top Losers', 'ipo-bulletin' ), 'render' => function() use ( $movers ) { ipob_render_sa_movers_rows( $movers['losers'] ?? array() ); }, 'col2' => __( 'Current', 'ipo-bulletin' ) ),
			) );

			ipob_render_sa_panel( 'wk52', __( '52 Week High / Low', 'ipo-bulletin' ), array(
				array( 'key' => 'high', 'label' => __( '52 Week High', 'ipo-bulletin' ), 'render' => function() use ( $fiftytwo ) { ipob_render_sa_52week_rows( $fiftytwo['near_high'] ?? array(), 'high' ); }, 'col2' => __( '52W High', 'ipo-bulletin' ) ),
				array( 'key' => 'low', 'label' => __( '52 Week Low', 'ipo-bulletin' ), 'render' => function() use ( $fiftytwo ) { ipob_render_sa_52week_rows( $fiftytwo['near_low'] ?? array(), 'low' ); }, 'col2' => __( '52W Low', 'ipo-bulletin' ) ),
			) );

			ipob_render_sa_panel( 'idx', __( 'Indices', 'ipo-bulletin' ), array(
				array( 'key' => 'indices', 'label' => __( 'Nifty · Sensex · Bank · VIX', 'ipo-bulletin' ), 'render' => function() use ( $indices ) { ipob_render_sa_index_rows( $indices ); }, 'col2' => __( 'Value', 'ipo-bulletin' ) ),
			) );
			?>
		</div>

		<script>
		(function(){
			document.querySelectorAll('.sa-tab-btn').forEach(function(btn){
				btn.addEventListener('click', function(){
					var panel  = btn.getAttribute('data-sa-panel');
					var target = btn.getAttribute('data-sa-tab');
					document.querySelectorAll('.sa-tab-btn[data-sa-panel="' + panel + '"]').forEach(function(b){ b.classList.remove('active'); });
					btn.classList.add('active');
					document.querySelectorAll('.sa-tab-body[data-sa-panel-body="' + panel + '"]').forEach(function(body){
						body.style.display = ( body.getAttribute('data-sa-tab-body') === target ) ? '' : 'none';
					});
				});
			});
		})();
		</script>

		<p class="pulse-note"><?php esc_html_e( 'Gainers/Losers and 52-Week High/Low are approximated from a fixed Nifty 50 basket via Yahoo Finance, not a full-exchange NSE scan — verify on your broker terminal before trading. Panels marked with a lock need a licensed NSE F&O data feed this theme doesn\'t include.', 'ipo-bulletin' ); ?></p>
	</section>
	<?php
}
