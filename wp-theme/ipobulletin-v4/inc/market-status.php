<?php
/**
 * Market open/closed status — NSE, BSE and MCX keep different hours AND
 * different holiday calendars, so each gets its own check rather than one
 * generic "market open" flag.
 *
 * Holiday dates below are sourced from Zerodha's published 2026 exchange
 * holiday calendar (zerodha.com/marketintel/holiday-calendar/), which in
 * turn follows NSE/BSE/MCX's own official notified holiday lists. There is
 * no free API for this — exchanges publish a new list each year as a PDF
 * circular — so this array needs a manual update in December/January each
 * year. When you do, just replace the two date arrays below; nothing else
 * in the theme needs to change.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** NSE & BSE equity-segment holidays for 2026 (weekday holidays only — weekends are already handled separately). Source: Zerodha holiday calendar. */
function ipob_nse_bse_holidays_2026() {
	return array(
		'2026-01-15', // Municipal Corporation Elections in Maharashtra
		'2026-01-26', // Republic Day
		'2026-03-03', // Holi
		'2026-03-26', // Shri Ram Navami
		'2026-03-31', // Shri Mahavir Jayanti
		'2026-04-03', // Good Friday
		'2026-04-14', // Dr. Baba Saheb Ambedkar Jayanti
		'2026-05-01', // Maharashtra Day
		'2026-05-28', // Bakri Eid
		'2026-06-26', // Moharram
		'2026-09-14', // Ganesh Chaturthi
		'2026-10-02', // Mahatma Gandhi Jayanti
		'2026-10-20', // Dussehra
		'2026-11-10', // Diwali-Balipratipada
		'2026-11-24', // Prakash Gurpurb Sri Guru Nanak Dev
		'2026-12-25', // Christmas
	);
}

/** MCX commodity-segment holidays for 2026 — a shorter, different list from NSE/BSE. Source: Zerodha holiday calendar. */
function ipob_mcx_holidays_2026() {
	return array(
		'2026-01-26', // Republic Day
		'2026-04-03', // Good Friday
		'2026-10-02', // Mahatma Gandhi Jayanti
		'2026-12-25', // Christmas
		// Independence Day (15 Aug 2026) and the Diwali Muhurat session (8 Nov
		// 2026) both fall on weekends this year, so they're already covered
		// by the weekend check below and aren't listed again here.
	);
}

/**
 * @param string $exchange 'nse' | 'bse' | 'mcx'
 * @return bool true if currently within regular trading hours (IST), Mon–Fri, and not a notified holiday.
 */
function ipob_is_market_open( $exchange ) {
	$ist = new DateTime( 'now', new DateTimeZone( 'Asia/Kolkata' ) );
	$day = (int) $ist->format( 'N' ); // 1 (Mon) .. 7 (Sun)
	if ( $day >= 6 ) return false; // weekend, all three exchanges closed

	$today = $ist->format( 'Y-m-d' );
	$holidays = in_array( $exchange, array( 'nse', 'bse' ), true ) ? ipob_nse_bse_holidays_2026() : ipob_mcx_holidays_2026();
	if ( in_array( $today, $holidays, true ) ) return false; // notified trading holiday

	$minutes_now = ( (int) $ist->format( 'H' ) ) * 60 + (int) $ist->format( 'i' );

	switch ( $exchange ) {
		case 'nse':
		case 'bse':
			// Equity cash session: 9:15 AM – 3:30 PM IST.
			return $minutes_now >= ( 9 * 60 + 15 ) && $minutes_now <= ( 15 * 60 + 30 );
		case 'mcx':
			// Commodity session: 9:00 AM – 11:30 PM IST (winter close is
			// sometimes 11:55 PM during US daylight-saving changeovers —
			// 11:30 PM is the safer year-round approximation).
			return $minutes_now >= ( 9 * 60 ) && $minutes_now <= ( 23 * 60 + 30 );
	}
	return false;
}

/**
 * Fetch live GIFT Nifty (NSE IX Nifty 50 Futures) from TradingView's high-speed scanner API.
 * Returns array( 'value' => float, 'change_pct' => float ) or null.
 */
function ipob_fetch_gift_nifty_quote() {
	return null; // Disabled direct third-party call per ORDERS_2026-10-22_1500

	$url = 'https://scanner.tradingview.com/futures/scan';
	$payload = wp_json_encode( array(
		'symbols' => array( 'tickers' => array( 'NSEIX:NIFTY1!' ) ),
		'columns' => array( 'close', 'change' ),
	) );

	$response = wp_remote_post( $url, array(
		'timeout' => 5,
		'headers' => array(
			'User-Agent'   => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
			'Content-Type' => 'application/json',
		),
		'body'    => $payload,
	) );

	if ( is_wp_error( $response ) || 200 !== wp_remote_retrieve_response_code( $response ) ) {
		return null;
	}

	$data = json_decode( wp_remote_retrieve_body( $response ), true );
	if ( ! empty( $data['data'][0]['d'] ) ) {
		$d = $data['data'][0]['d'];
		return array(
			'value'      => (float) $d[0],
			'change_pct' => (float) $d[1],
		);
	}

	return null;
}

/** Render the top status strip — NSE/BSE/MCX live dots + Nifty/Sensex/VIX/GIFT Nifty, matching the "Midnight Capital Intelligence" terminal header. All values real; MCX shows open/closed only since we have no live MCX price feed. */
function ipob_render_market_status_bar() {
	$exchanges = array(
		'nse' => __( 'NSE', 'ipo-bulletin' ),
		'bse' => __( 'BSE', 'ipo-bulletin' ),
		'mcx' => __( 'MCX', 'ipo-bulletin' ),
	);

	$ticker = function_exists( 'ipob_get_ticker_indices' ) ? ipob_get_ticker_indices() : array();
	$cached = array(
		'nifty'      => ( isset( $ticker['NIFTY 50'] ) && '—' !== $ticker['NIFTY 50']['value'] ) ? $ticker['NIFTY 50'] : null,
		'sensex'     => ( isset( $ticker['SENSEX'] ) && '—' !== $ticker['SENSEX']['value'] ) ? $ticker['SENSEX'] : null,
		'vix'        => ( isset( $ticker['INDIA VIX'] ) && '—' !== $ticker['INDIA VIX']['value'] ) ? $ticker['INDIA VIX'] : null,
		'gift_nifty' => null,
	);

	$ist = new DateTime( 'now', new DateTimeZone( 'Asia/Kolkata' ) );
	?>
	<div class="market-status-bar">
		<div class="market-status-inner">
			<?php foreach ( $exchanges as $key => $label ) :
				$open = ipob_is_market_open( $key );
			?>
				<span class="status-pill">
					<span class="status-dot <?php echo $open ? 'dot-open' : 'dot-closed'; ?>"></span>
					<?php echo esc_html( $label ); ?>:
					<b><?php echo $open ? esc_html__( 'LIVE', 'ipo-bulletin' ) : esc_html__( 'CLOSED', 'ipo-bulletin' ); ?></b>
				</span>
			<?php endforeach; ?>
			<span class="status-sep">|</span>
			<span class="status-time">🕐 IST <?php echo esc_html( $ist->format( 'g:i A' ) ); ?></span>
			<span class="status-sep status-sep-lg">|</span>
			<div class="status-indices">
				<?php if ( ! empty( $cached['nifty'] ) ) : ?>
					<span>NIFTY 50 <b class="num"><?php echo esc_html( number_format( $cached['nifty']['value'], 2 ) ); ?></b> <b class="num <?php echo $cached['nifty']['change_pct'] >= 0 ? 'up' : 'down'; ?>"><?php echo $cached['nifty']['change_pct'] >= 0 ? '+' : ''; ?><?php echo esc_html( number_format( $cached['nifty']['change_pct'], 2 ) ); ?>%</b></span>
				<?php endif; ?>
				<?php if ( ! empty( $cached['sensex'] ) ) : ?>
					<span>SENSEX <b class="num"><?php echo esc_html( number_format( $cached['sensex']['value'], 2 ) ); ?></b> <b class="num <?php echo $cached['sensex']['change_pct'] >= 0 ? 'up' : 'down'; ?>"><?php echo $cached['sensex']['change_pct'] >= 0 ? '+' : ''; ?><?php echo esc_html( number_format( $cached['sensex']['change_pct'], 2 ) ); ?>%</b></span>
				<?php endif; ?>
				<?php if ( ! empty( $cached['vix'] ) ) : ?>
					<span>INDIA VIX <b class="num"><?php echo esc_html( number_format( $cached['vix']['value'], 2 ) ); ?></b> <b class="num <?php echo $cached['vix']['change_pct'] >= 0 ? 'up' : 'down'; ?>"><?php echo $cached['vix']['change_pct'] >= 0 ? '+' : ''; ?><?php echo esc_html( number_format( $cached['vix']['change_pct'], 2 ) ); ?>%</b></span>
				<?php endif; ?>
				<?php if ( ! empty( $cached['gift_nifty'] ) ) : ?>
					<span id="ipob-gift-nifty-live">GIFT NIFTY <b class="num"><?php echo esc_html( number_format( $cached['gift_nifty']['value'], 2 ) ); ?></b> <b class="num <?php echo $cached['gift_nifty']['change_pct'] >= 0 ? 'up' : 'down'; ?>"><?php echo $cached['gift_nifty']['change_pct'] >= 0 ? '+' : ''; ?><?php echo esc_html( number_format( $cached['gift_nifty']['change_pct'], 2 ) ); ?>%</b></span>
				<?php else : ?>
					<span id="ipob-gift-nifty-live">GIFT NIFTY <b class="num">--</b></span>
				<?php endif; ?>
			</div>
			<span class="status-note"><?php esc_html_e( 'IST · automated real-time feeds', 'ipo-bulletin' ); ?></span>
		</div>
	</div>
	<script>
	(function(){
		function updateLiveGiftNifty() {
			var el = document.getElementById('ipob-gift-nifty-live');
			if (!el) return;
			fetch('https://scanner.tradingview.com/futures/scan', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ symbols: { tickers: ['NSEIX:NIFTY1!'] }, columns: ['close', 'change'] })
			})
			.then(function(r){ return r.json(); })
			.then(function(d){
				if (d && d.data && d.data[0] && d.data[0].d) {
					var p = d.data[0].d[0];
					var c = d.data[0].d[1];
					var isUp = c >= 0;
					var fP = Number(p).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
					var fC = (isUp ? '+' : '') + Number(c).toFixed(2) + '%';
					el.innerHTML = 'GIFT NIFTY <b class="num">' + fP + '</b> <b class="num ' + (isUp ? 'up' : 'down') + '">' + fC + '</b>';
				}
			})
			.catch(function(){});
		}
		// Run immediate check if server cache had empty, then poll every 45s
		if (document.getElementById('ipob-gift-nifty-live') && document.getElementById('ipob-gift-nifty-live').textContent.indexOf('--') !== -1) {
			updateLiveGiftNifty();
		}
		setInterval(updateLiveGiftNifty, 45000);
	})();
	</script>
	<?php
}
