<?php
/**
 * Market Pulse — a Moneycontrol/CoinMarketCap-style snapshot section for the
 * home page. Since Moneycontrol, Economic Times, Reuters and The Hindu do not
 * offer free public APIs to redistribute their articles, this pulls each
 * outlet's own public RSS feed (which they publish specifically for this
 * purpose) and links out to their original headlines with attribution —
 * that is the legal, standard way sites like this aggregate news.
 *
 * If you later license a paid news API, swap the fetch function below and
 * everything downstream (the widget markup) keeps working unchanged.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

function ipob_get_market_headlines() {
	$cached = get_transient( 'ipob_market_headlines' );
	if ( false !== $cached ) return $cached;

	// Public RSS feeds — each outlet publishes these for exactly this kind of use.
	$feeds = array(
		'Economic Times' => 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
		'Moneycontrol'   => 'https://www.moneycontrol.com/rss/marketreports.xml',
		'Reuters'        => 'https://feeds.reuters.com/reuters/INbusinessNews',
		'The Hindu'      => 'https://www.thehindu.com/business/markets/feeder/default.rss',
	);

	$all_items = array();
	foreach ( $feeds as $source => $url ) {
		$rss = fetch_feed( $url );
		if ( is_wp_error( $rss ) ) continue;
		$items = $rss->get_items( 0, 3 );
		foreach ( $items as $item ) {
			$all_items[] = array(
				'source' => $source,
				'title'  => $item->get_title(),
				'link'   => $item->get_permalink(),
				'date'   => $item->get_date( 'U' ),
			);
		}
	}

	// Newest first, cap at 10 for the widget.
	usort( $all_items, function( $a, $b ) { return $b['date'] - $a['date']; } );
	$all_items = array_slice( $all_items, 0, 10 );

	set_transient( 'ipob_market_headlines', $all_items, 2 * HOUR_IN_SECONDS );
	return $all_items;
}

/** Render the Market Pulse section markup — used on front-page.php */
function ipob_render_market_pulse() {
	$headlines = ipob_get_market_headlines();
	if ( empty( $headlines ) ) return;
	?>
	<section class="market-pulse">
		<div class="section-head">
			<h2><?php esc_html_e( 'Market pulse', 'ipo-bulletin' ); ?></h2>
			<span class="meta"><?php esc_html_e( 'Headlines from across the financial press', 'ipo-bulletin' ); ?></span>
		</div>
		<div class="pulse-grid">
			<?php foreach ( $headlines as $item ) : ?>
				<a class="pulse-item" href="<?php echo esc_url( $item['link'] ); ?>" target="_blank" rel="noopener noreferrer nofollow">
					<span class="pulse-source"><?php echo esc_html( $item['source'] ); ?></span>
					<span class="pulse-title"><?php echo esc_html( $item['title'] ); ?></span>
				</a>
			<?php endforeach; ?>
		</div>
		<p class="pulse-note"><?php esc_html_e( 'Headlines link to the original publisher. IPO Bulletin does not reproduce third-party articles.', 'ipo-bulletin' ); ?></p>
	</section>
	<?php
}
