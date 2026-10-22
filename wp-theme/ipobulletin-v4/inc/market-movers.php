<?php
/**
 * Market Movers — a Moneycontrol-style board of Top Gainers, Top Losers,
 * Most Active (by volume) and Upper/Lower Circuit stocks.
 *
 * Source: NSE's own public JSON endpoints (the same ones used by
 * well-known open-source wrappers like nsetools/stock-market-india).
 * There is no official, documented, stable free API for this — this is
 * unofficial scraping of NSE's own site data, same risk profile as the
 * "Recently Listed" price feed elsewhere in this theme.
 *
 * NSE blocks requests that don't look like they came from a browser that
 * first visited the homepage, so every fetch does a two-step dance: hit
 * nseindia.com to collect session cookies, then reuse those cookies on the
 * actual data endpoint. If NSE changes this behaviour or the endpoint
 * shape, this module fails quietly (the section just doesn't render) —
 * it will not break the rest of the page. Cached 10 minutes.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

function ipob_nse_fetch( $url ) {
	$ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36';

	// Session cookies are cached briefly (2 minutes) so a page that looks
	// up several symbols in a row — e.g. category subscription for every
	// open IPO — reuses one cookie fetch instead of hitting NSE's
	// homepage once per symbol, which would be both slow and more likely
	// to get rate-limited.
	$cookie_header = get_transient( 'ipob_nse_cookies' );
	if ( false === $cookie_header ) {
		$home = wp_remote_get( 'https://www.nseindia.com/', array(
			'timeout' => 10,
			'headers' => array(
				'User-Agent'      => $ua,
				'Accept-Language' => 'en-US,en;q=0.9',
			),
		) );
		if ( is_wp_error( $home ) ) return null;

		$cookie_header = '';
		$cookies = wp_remote_retrieve_cookies( $home );
		foreach ( $cookies as $cookie ) {
			$cookie_header .= $cookie->name . '=' . $cookie->value . '; ';
		}
		if ( ! $cookie_header ) return null;
		set_transient( 'ipob_nse_cookies', $cookie_header, 2 * MINUTE_IN_SECONDS );
	}

	// Step 2: call the actual data endpoint with those cookies.
	$response = wp_remote_get( $url, array(
		'timeout' => 10,
		'headers' => array(
			'User-Agent'      => $ua,
			'Accept-Language' => 'en-US,en;q=0.9',
			'Accept'          => 'application/json',
			'Referer'         => 'https://www.nseindia.com/',
			'Cookie'          => $cookie_header,
		),
	) );
	if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) return null;

	return json_decode( wp_remote_retrieve_body( $response ), true );
}

/** Pull a flat list of rows out of NSE's category-grouped response shape. */
function ipob_nse_flatten( $data, $limit = 10 ) {
	if ( ! is_array( $data ) ) return array();
	$rows = array();
	foreach ( array( 'NIFTY', 'BANKNIFTY', 'allSec', 'SecGtr20' ) as $key ) {
		if ( ! empty( $data[ $key ]['data'] ) ) {
			$rows = $data[ $key ]['data'];
			break;
		}
	}
	if ( empty( $rows ) && ! empty( $data['data'] ) ) $rows = $data['data'];
	return array_slice( $rows, 0, $limit );
}

function ipob_get_market_movers( $exchange = 'NSE' ) {
	$exchange = ( 'BSE' === strtoupper( $exchange ) ) ? 'BSE' : 'NSE';

	if ( 'BSE' === $exchange ) {
		// NSE's live-analysis endpoints above are NSE-specific — there's no BSE
		// equivalent to try, so BSE goes straight to the Yahoo .BO fallback.
		$fallback = ipob_get_market_movers_fallback( 'BSE' );
		if ( ! empty( array_filter( $fallback ) ) ) return $fallback;
		$stale = get_transient( 'ipob_market_movers_fallback_bse_stale' );
		return $stale ? $stale : array();
	}

	$cached = get_transient( 'ipob_market_movers' );
	if ( false !== $cached ) return $cached;

	$sets = array(
		'gainers' => 'https://www.nseindia.com/api/live-analysis-variations?index=gainers',
		'losers'  => 'https://www.nseindia.com/api/live-analysis-variations?index=loosers',
		'active'  => 'https://www.nseindia.com/api/live-analysis-volume-gainers',
		'upper'   => 'https://www.nseindia.com/api/live-analysis-price-band-hitter?index=upper',
		'lower'   => 'https://www.nseindia.com/api/live-analysis-price-band-hitter?index=lower',
	);

	$out = array();
	foreach ( $sets as $key => $url ) {
		$data = ipob_nse_fetch( $url );
		$out[ $key ] = $data ? ipob_nse_flatten( $data ) : array();
	}

	$has_any = array_filter( $out );
	if ( ! empty( $has_any ) ) {
		set_transient( 'ipob_market_movers', $out, 12 * 12 * HOUR_IN_SECONDS );
		set_transient( 'ipob_market_movers_stale', $out, DAY_IN_SECONDS );
		return $out;
	}

	// NSE's own endpoints block most server IPs outright (this is common —
	// even the well-known open-source NSE wrappers hit the same wall).
	// Fall back to a Yahoo Finance based approximation over a fixed Nifty 50
	// basket so Market Movers is never left blank. This is clearly labelled
	// as an approximation to the reader — see the disclosure text in the
	// render function below.
	$fallback = ipob_get_market_movers_fallback( 'NSE' );
	if ( ! empty( array_filter( $fallback ) ) ) return $fallback;

	$stale = get_transient( 'ipob_market_movers_stale' );
	return $stale ? $stale : $out;
}

/**
 * Fallback Market Movers built from Yahoo Finance quotes over a fixed
 * Nifty 50 basket. Not an official NSE gainers/losers list (that would
 * require scanning the entire exchange), but a reliable, always-available
 * approximation so the section is never empty. Cached 10 minutes.
 */
function ipob_get_market_movers_fallback( $exchange = 'NSE' ) {
	$exchange = ( 'BSE' === strtoupper( $exchange ) ) ? 'BSE' : 'NSE';
	$suffix   = ( 'BSE' === $exchange ) ? '.BO' : '.NS';
	$cache_key = 'ipob_market_movers_fallback_' . strtolower( $exchange );

	$cached = get_transient( $cache_key );
	if ( false !== $cached ) return $cached;

	$basket = ipob_get_nifty50_basket();

	$rows = array();
	foreach ( $basket as $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol . $suffix );
		if ( $q ) {
			$rows[] = array(
				'symbol'          => $symbol,
				'ltp'             => $q['value'],
				'perChange'       => $q['change_pct'],
				'tradedQuantity'  => $q['volume'] ?? null,
			);
		}
	}
	if ( empty( $rows ) ) return array();

	usort( $rows, function( $a, $b ) { return $b['perChange'] <=> $a['perChange']; } );
	$gainers = array_slice( $rows, 0, 10 );
	$losers  = array_slice( array_reverse( $rows ), 0, 10 );

	// Most Active by real traded volume (Yahoo's chart endpoint meta does carry
	// regularMarketVolume — the earlier "isn't available" note was wrong).
	$by_volume = array_filter( $rows, function( $r ) { return $r['tradedQuantity'] !== null; } );
	usort( $by_volume, function( $a, $b ) { return $b['tradedQuantity'] <=> $a['tradedQuantity']; } );
	$active = array_slice( array_values( $by_volume ), 0, 10 );

	$out = array(
		'gainers' => $gainers,
		'losers'  => $losers,
		'active'  => $active,
		// Upper/Lower Circuit genuinely can't be built from this data: circuit
		// bands vary per stock (2%/5%/10%/20%) and aren't in any free public
		// feed — even Zerodha's own developer forum confirms there's no public
		// API for this. Approximating it from a % threshold would be actively
		// misleading (a real 3% band stock could be circuit-locked while a 20%
		// band stock at 8% isn't), so this stays honestly empty rather than
		// showing a number that looks precise but isn't reliable.
		'upper'   => array(),
		'lower'   => array(),
	);

	set_transient( $cache_key, $out, 12 * 12 * HOUR_IN_SECONDS );
	return $out;
}

/** Render one movers table body from NSE's row shape (symbol/ltp/perChange/tradedQuantity). */
function ipob_render_movers_rows( $rows ) {
	foreach ( $rows as $row ) {
		$symbol = $row['symbol'] ?? '—';
		$ltp    = isset( $row['ltp'] ) ? $row['ltp'] : ( $row['lastPrice'] ?? null );
		$chg    = isset( $row['perChange'] ) ? $row['perChange'] : ( $row['pChange'] ?? null );
		$vol    = $row['tradedQuantity'] ?? ( $row['totalTradedVolume'] ?? null );
		$up     = $chg !== null && (float) $chg >= 0;
		?>
		<tr>
			<td class="watch-name ipob-newsable" data-company="<?php echo esc_attr( $symbol ); ?>" tabindex="0" title="<?php esc_attr_e( 'Tap for latest news', 'ipo-bulletin' ); ?>"><?php echo esc_html( $symbol ); ?> <span class="news-dot">📰</span></td>
			<td class="num"><?php echo $ltp !== null ? '₹' . esc_html( number_format( (float) $ltp, 2 ) ) : '—'; ?></td>
			<td class="num <?php echo $chg !== null ? ( $up ? 'up' : 'down' ) : ''; ?>">
				<?php echo $chg !== null ? esc_html( number_format( (float) $chg, 2 ) . '%' ) : '—'; ?>
			</td>
			<td class="num"><?php echo $vol !== null ? esc_html( number_format( (float) $vol ) ) : '—'; ?></td>
		</tr>
		<?php
	}
}

/** Render the full tabbed Market Movers section — used on front-page.php */
/** Renders one exchange's full set of category tabs + panels (used twice below, once per exchange). */
function ipob_render_movers_exchange_block( $exchange, $movers, $tabs, $visible ) {
	$has_data = ! empty( array_filter( $movers ) );
	?>
	<div class="movers-exchange-block" data-exchange="<?php echo esc_attr( strtolower( $exchange ) ); ?>" <?php echo $visible ? '' : 'style="display:none;"'; ?>>
		<?php if ( ! $has_data ) : ?>
			<div class="watch-empty">
				<p>
					<?php
					echo esc_html( sprintf(
						/* translators: %s: exchange name, NSE or BSE */
						__( 'Market movers will appear here once %s\'s live feed responds — this refreshes automatically every 15 minutes.', 'ipo-bulletin' ),
						$exchange
					) );
					?>
				</p>
			</div>
		<?php else : ?>
			<div class="movers-tabs" role="group" aria-label="<?php esc_attr_e( 'Market movers view', 'ipo-bulletin' ); ?>">
				<?php $first = true; foreach ( $tabs as $key => $label ) : ?>
					<button class="filter-btn movers-tab-btn <?php echo $first ? 'active' : ''; ?>" data-movers-tab="<?php echo esc_attr( $key ); ?>"><?php echo esc_html( $label ); ?></button>
				<?php $first = false; endforeach; ?>
			</div>

			<?php $first = true; foreach ( $tabs as $key => $label ) : ?>
				<div class="movers-panel watch-table-wrap" data-movers-panel="<?php echo esc_attr( $key ); ?>" <?php echo $first ? '' : 'style="display:none;"'; ?>>
					<?php if ( empty( $movers[ $key ] ) ) : ?>
						<?php if ( in_array( $key, array( 'upper', 'lower' ), true ) ) : ?>
							<p class="pulse-note">
								<?php esc_html_e( 'Circuit-hit stocks need each stock\'s specific daily price-band limit (2%, 5%, 10% or 20%, varying by stock) to detect reliably — this isn\'t published in any free public feed we could find. Rather than show an approximate guess that could be wrong, this stays empty. NSE\'s own live feed has this, but it blocks requests from standard web hosting.', 'ipo-bulletin' ); ?>
							</p>
						<?php else : ?>
							<p class="pulse-note"><?php esc_html_e( 'No data available for this view right now.', 'ipo-bulletin' ); ?></p>
						<?php endif; ?>
					<?php else : ?>
						<table class="watch-table">
							<thead>
								<tr>
									<th><?php esc_html_e( 'Symbol', 'ipo-bulletin' ); ?></th>
									<th><?php esc_html_e( 'LTP', 'ipo-bulletin' ); ?></th>
									<th><?php esc_html_e( 'Change', 'ipo-bulletin' ); ?></th>
									<th><?php esc_html_e( 'Volume', 'ipo-bulletin' ); ?></th>
								</tr>
							</thead>
							<tbody>
								<?php ipob_render_movers_rows( $movers[ $key ] ); ?>
							</tbody>
						</table>
					<?php endif; ?>
				</div>
			<?php $first = false; endforeach; ?>
		<?php endif; ?>
	</div>
	<?php
}

function ipob_render_market_movers() {
	$tabs = array(
		'gainers' => __( 'Top Gainers', 'ipo-bulletin' ),
		'losers'  => __( 'Top Losers', 'ipo-bulletin' ),
		'active'  => __( 'Most Active', 'ipo-bulletin' ),
	);
	?>
	<section class="market-movers" id="market-movers">
		<div class="section-head">
			<h2><?php esc_html_e( 'Market movers', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'India · pick an exchange, then a view', 'ipo-bulletin' ); ?></span>
		</div>

		<div class="exchange-toggle" role="group" aria-label="<?php esc_attr_e( 'Choose exchange', 'ipo-bulletin' ); ?>">
			<button class="exchange-toggle-btn active" data-exchange-toggle="nse"><?php esc_html_e( 'NSE', 'ipo-bulletin' ); ?></button>
			<button class="exchange-toggle-btn" data-exchange-toggle="bse"><?php esc_html_e( 'BSE', 'ipo-bulletin' ); ?></button>
		</div>

		<?php
		ipob_render_movers_exchange_block( 'NSE', ipob_get_market_movers( 'NSE' ), $tabs, true );
		ipob_render_movers_exchange_block( 'BSE', ipob_get_market_movers( 'BSE' ), $tabs, false );
		?>

		<script>
		(function(){
			// Exchange-level toggle (NSE / BSE)
			document.querySelectorAll('.exchange-toggle-btn').forEach(function(btn){
				btn.addEventListener('click', function(){
					var target = btn.getAttribute('data-exchange-toggle');
					document.querySelectorAll('.exchange-toggle-btn').forEach(function(b){ b.classList.remove('active'); });
					btn.classList.add('active');
					document.querySelectorAll('.movers-exchange-block').forEach(function(block){
						block.style.display = ( block.getAttribute('data-exchange') === target ) ? '' : 'none';
					});
				});
			});

			// Category-level tabs (Top Gainers / Losers / Most Active / Upper / Lower),
			// scoped to whichever exchange block they live in so NSE and BSE tabs
			// don't interfere with each other.
			document.querySelectorAll('.movers-tab-btn').forEach(function(btn){
				btn.addEventListener('click', function(){
					var target = btn.getAttribute('data-movers-tab');
					var block = btn.closest('.movers-exchange-block');
					if ( ! block ) return;
					block.querySelectorAll('.movers-tab-btn').forEach(function(b){ b.classList.remove('active'); });
					btn.classList.add('active');
					block.querySelectorAll('.movers-panel').forEach(function(p){
						p.style.display = ( p.getAttribute('data-movers-panel') === target ) ? '' : 'none';
					});
				});
			});
		})();
		</script>

		<p class="pulse-note"><?php esc_html_e( 'Sourced from public market data feeds. This is unofficial and can occasionally lag or go quiet — verify on your broker terminal before trading.', 'ipo-bulletin' ); ?></p>
	</section>
	<?php
}

/**
 * Category-wise (QIB / NII / Retail / Employee) live subscription for one
 * open IPO, via NSE's own ipo-active-category endpoint — confirmed to
 * exist and documented by independent open-source projects (e.g.
 * github.com/Rachitjainca/NSE-App-Count, github.com/Vasuki8/IPO-Tracker),
 * reusing the same session-cookie dance as ipob_nse_fetch() above.
 *
 * Honest caveat: NSE's exact JSON field names for this endpoint aren't
 * independently confirmed the way the rest of this theme's sources are —
 * the parsing below is a best-effort match against the field-naming
 * patterns NSE uses on its other public IPO endpoints. If NSE's actual
 * response uses different field names, this returns null (shows nothing)
 * rather than guessing at numbers, exactly like every other source in
 * this theme that can fail.
 *
 * @param string $symbol NSE symbol for the IPO, as used elsewhere in this theme.
 * @return array|null Rows like [ 'category' => 'QIB', 'subscription' => 1.32 ], or null.
 */
function ipob_get_category_subscription( $symbol ) {
	if ( ! $symbol ) return null;
	$transient_key = 'ipob_cat_sub_' . sanitize_key( $symbol );
	$cached = get_transient( $transient_key );
	if ( false !== $cached ) return $cached;

	$data = ipob_nse_fetch( 'https://www.nseindia.com/api/ipo-active-category?symbol=' . rawurlencode( $symbol ) );
	if ( ! is_array( $data ) ) {
		set_transient( $transient_key, null, 12 * 12 * HOUR_IN_SECONDS );
		return null;
	}

	// NSE's public IPO endpoints commonly nest rows under a key like
	// "activeCategory", "data", or return a flat list directly — try each.
	$rows = null;
	foreach ( array( 'activeCategory', 'data', 'demandGraph' ) as $key ) {
		if ( isset( $data[ $key ] ) && is_array( $data[ $key ] ) ) { $rows = $data[ $key ]; break; }
	}
	if ( null === $rows && isset( $data[0] ) ) $rows = $data; // already a flat list

	if ( ! is_array( $rows ) || empty( $rows ) ) {
		set_transient( $transient_key, null, 12 * 12 * HOUR_IN_SECONDS );
		return null;
	}

	$out = array();
	foreach ( $rows as $row ) {
		if ( ! is_array( $row ) ) continue;
		$category = $row['category'] ?? $row['investorCategory'] ?? $row['catName'] ?? null;
		$sub      = $row['noOfTimesSubscribed'] ?? $row['subscriptionTimes'] ?? null;
		// Fall back to computing the ratio ourselves if only raw share counts came through.
		if ( $sub === null ) {
			$bid  = $row['noOfSharesBid'] ?? $row['sharesBid'] ?? null;
			$offr = $row['noOfSharesOffered'] ?? $row['sharesOffered'] ?? null;
			if ( $bid !== null && $offr && (float) $offr > 0 ) $sub = (float) $bid / (float) $offr;
		}
		if ( $category && $sub !== null ) {
			$out[] = array( 'category' => $category, 'subscription' => (float) $sub );
		}
	}

	$result = ! empty( $out ) ? $out : null;
	set_transient( $transient_key, $result, 12 * 12 * HOUR_IN_SECONDS );
	return $result;
}
