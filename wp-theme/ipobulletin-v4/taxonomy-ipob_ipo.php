<?php
/**
 * IPO hub (4.0.9): one living page per issue.
 *
 * Key facts come from the merged snapshot (official + exchange + pushed IPO Guru data), never from "—"
 * placeholders; the coverage list is a dated timeline (newest day open, older days collapsed, jump list,
 * pagination past 30 updates). Everything is server-rendered: no JS is needed to read the page.
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$term        = get_queried_object();
$hub_type    = 'term';
$hub_id      = ( $term && isset( $term->term_id ) ) ? (int) $term->term_id : 0;
$term_name   = $term ? $term->name : 'Company IPO Hub';
$term_desc   = $term ? $term->description : '';
$is_hub_post = is_singular( 'ipob_hub' );
if ( $is_hub_post ) {
	$hub_type  = 'post';
	$hub_id    = (int) get_the_ID();
	$term_name = get_the_title( $hub_id );
	$term_desc = '';
}

$meta = function ( $key, $default = '' ) use ( $hub_type, $hub_id ) {
	if ( function_exists( 'ipob_data_hub_meta' ) && $hub_id ) {
		return ipob_data_hub_meta( $hub_type, $hub_id, $key, $default );
	}
	return $default;
};

// Live row for this issue (name matched, punctuation and Limited/Ltd removed).
$live = array();
if ( class_exists( 'IPOB_Data' ) ) {
	$key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $term_name ) : strtolower( $term_name );
	foreach ( (array) IPOB_Data::get_merged_snapshot() as $row ) {
		$rk = function_exists( 'ipob_match_key' ) ? ipob_match_key( $row['name'] ?? '' ) : strtolower( (string) ( $row['name'] ?? '' ) );
		if ( $rk === $key ) { $live = $row; break; }
	}
}
// T+3 rule: fill missing milestone dates from close_date (Part 4.3)
if ( function_exists( 'ipob_estimate_dates' ) && is_array( $live ) ) {
	$live = ipob_estimate_dates( $live );
}
$f = function ( $name, $default = '' ) use ( $live, $meta ) {
	if ( isset( $live[ $name ] ) && '' !== $live[ $name ] && null !== $live[ $name ] ) return $live[ $name ];
	return $meta( $name, $default );
};

$status_raw   = strtolower( (string) $f( 'status' ) );
$hub_board    = (string) $f( 'board' );
$open_date    = (string) $f( 'open_date' );
$close_date   = (string) $f( 'close_date' );
$listing_date = (string) $f( 'listing_date' );
$price_band   = (string) $f( 'price_band' );
$issue_price  = (string) $f( 'issue_price' );
$listing_price= (string) $f( 'listing_price' );
$subscription = $f( 'subscription' );
$gmp          = $f( 'gmp' );
$gmp_updated  = (string) $f( 'gmp_updated' );
$lot_size     = (int) $f( 'lot_size' );
$issue_size   = (string) $f( 'issue_size' );

$is_listed   = 'listed' === $status_raw;
$is_open     = in_array( $status_raw, array( 'open', 'bidding', 'live' ), true )
	|| ( '' !== $close_date && $close_date >= gmdate( 'Y-m-d' ) && $open_date && $open_date <= gmdate( 'Y-m-d' ) );
$pill        = function_exists( 'ipob_status_label' ) ? ipob_status_label( array_merge( array( 'status' => $status_raw ), $live ) ) : ( $is_listed ? 'Listed' : ( $is_open ? 'Open' : 'Upcoming' ) );
$fmt         = function ( $iso, $fallback = 'To be announced' ) {
	if ( '' === trim( (string) $iso ) ) return $fallback;
	return function_exists( 'ipob_short_date' ) ? ipob_short_date( $iso ) : (string) $iso;
};
$subscription_text = ( null !== $subscription && '' !== $subscription ) ? ipob_format_subscription( $subscription ) : ( $is_open ? 'Live subscription not published yet' : 'Not yet available' );
$gmp_text          = function_exists( 'ipob_gmp_hub_text' ) ? ipob_gmp_hub_text( $gmp ) : ( ( null !== $gmp && '' !== $gmp ) ? '₹' . $gmp : 'Not available' );
$hub_facts_empty   = empty( $price_band ) && ! $lot_size && empty( $issue_size )
	&& empty( $open_date ) && empty( $close_date ) && empty( $listing_date )
	&& empty( $subscription ) && empty( $gmp );
if ( $hub_facts_empty ) {
	add_action( 'wp_head', function () { echo '<meta name="robots" content="noindex,follow">' . "\n"; } );
}
$h1 = trim( preg_replace( '/\s+IPO$/i', '', $term_name ) ) . ' IPO: Dates, Price Band, GMP, Subscription and Listing';
?>
<main class="container" style="padding-top:24px; padding-bottom:24px;">
	<div style="padding-bottom:16px;">
		<div class="hero-pill-row">
			<span class="badge-teal"><?php echo ( 'sme' === strtolower( $hub_board ) ) ? 'SME' : 'Mainboard'; ?></span>
			<span class="badge-teal ipob-status-pill"><?php echo esc_html( $pill ); ?></span>
			<span class="badge-teal"><?php echo esc_html( $fmt( $open_date, 'Window to be announced' ) ); ?></span>
		</div>
		<h1 class="hero-title" style="margin:10px 0 8px;"><?php echo esc_html( $h1 ); ?></h1>
		<?php if ( $term_desc ) : ?><p class="hero-sub"><?php echo esc_html( $term_desc ); ?></p><?php endif; ?>
	</div>

	<!-- SECTION NAV (N14): plain anchors, so it works with JS off and a no-JS sticky bar -->
	<nav class="ipob-hub-tabs" aria-label="Sections of this IPO page">
		<a href="#facts">Details</a>
		<a href="#timeline">Timeline</a>
		<a href="#gmp">GMP</a>
		<a href="#subscription">Subscription</a>
		<a href="#documents">Documents</a>
		<a href="#allotment">Allotment</a>
		<a href="#news">News</a>
		<a href="#calculator">Calculator</a>
	</nav>

	<!-- KEY FACTS -->
	<div class="hero-card" id="facts" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 12px;">Key facts</h2>
			<?php if ( $hub_facts_empty ) : ?>
				<p style="font-size:14px; color:var(--text-muted);">Dates and price band not announced yet; we update this page automatically.</p>
			<?php else : ?>
			<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:16px;">
			<div><div class="metric-box-label">Board</div><div class="metric-box-val"><?php echo ( 'sme' === strtolower( $hub_board ) ) ? 'NSE Emerge / BSE SME' : 'NSE / BSE Mainboard'; ?></div></div>
			<div><div class="metric-box-label">Price band</div><div class="metric-box-val tnum"><?php echo esc_html( '' !== $price_band ? $price_band : 'To be announced' ); ?></div></div>
			<div><div class="metric-box-label">Lot size</div><div class="metric-box-val tnum"><?php echo $lot_size > 0 ? esc_html( number_format_i18n( $lot_size ) . ' Shares' ) : 'To be announced'; ?></div></div>
			<div><div class="metric-box-label">Issue size</div><div class="metric-box-val tnum"><?php echo esc_html( '' !== $issue_size ? ipob_format_issue_size( $issue_size ) : 'To be announced' ); ?></div>
			<div><div class="metric-box-label">Opens</div><div class="metric-box-val tnum"><?php echo esc_html( $fmt( $open_date ) ); ?></div></div>
			<div><div class="metric-box-label">Closes</div><div class="metric-box-val tnum"><?php echo esc_html( $fmt( $close_date ) ); ?></div></div>
			<div><div class="metric-box-label">Listing</div><div class="metric-box-val tnum"><?php echo esc_html( $fmt( $listing_date ) ); ?></div></div>
			<div id="subscription"><div class="metric-box-label">Subscription</div><div class="metric-box-val tnum"><?php echo esc_html( $is_listed && '' === (string) $subscription ? 'Closed' : $subscription_text ); ?></div></div>
			<div id="gmp"><div class="metric-box-label">Unofficial GMP</div><div class="metric-box-val tnum"><?php echo esc_html( $gmp_text ); ?></div>
				<?php if ( $gmp_updated ) : ?><div class="gmp-updated">Updated <?php echo esc_html( ipob_format_gmp_time( $gmp_updated ) ); ?></div><?php endif; ?></div>
			<?php if ( $is_listed ) : ?>
				<div><div class="metric-box-label">Issue price</div><div class="metric-box-val tnum"><?php echo '' !== $issue_price ? '₹' . esc_html( $issue_price ) : 'To be announced'; ?></div></div>
				<div><div class="metric-box-label">Listing price</div><div class="metric-box-val tnum"><?php echo '' !== $listing_price ? '₹' . esc_html( $listing_price ) : 'To be announced'; ?></div></div>
			<?php endif; ?>
		</div>
		<p style="font-size:12px; color:var(--text-muted); margin:12px 0 0;">Dates, price band and lot size come from the exchange feeds. The grey-market premium is unofficial and tracked by IPO Bulletin; it is not a listing price.</p>
			<?php endif; ?>
		</div>

	<?php if ( function_exists( 'ipob_hubs_follow_block' ) ) { echo ipob_hubs_follow_block( 'Follow ' . $term_name . ' updates' ); } ?>

	<?php
	// Milestone timeline: 6 steps with real dates, T+3 estimation for missing (Part 4.3)
	if ( function_exists( 'ipob_milestone_timeline' ) && ! empty( $open_date ) ) :
		echo ipob_milestone_timeline( $live );
	endif;
	?>

	<?php
	// ---------------------------------------------------------------- brief, financials, objects, documents, milestones
	// Each block reads term/post meta written by the pipeline; a missing block is not rendered at all.
	$get = function ( $key ) use ( $meta ) {
		$v = $meta( $key, '' );
		if ( '' === $v ) {
			return null;
		}
		$decoded = json_decode( (string) $v, true );
		return ( JSON_ERROR_NONE === json_last_error() ) ? $decoded : $v;
	};
	$brief      = $get( 'brief' );
	$brief_date = (string) $meta( 'brief_updated', '' );
	$financials = $get( 'financials' );
	$objects    = $get( 'objects' );
	$reservation= $get( 'reservation' );
	$documents  = $get( 'documents' );
	$milestones = $get( 'milestones' );
	$logo_url   = (string) $meta( 'logo_url', '' );
	$logo_source= (string) $meta( 'logo_source', '' );
	$initials   = strtoupper( mb_substr( preg_replace( '/[^A-Za-z ]/', '', $term_name ), 0, 1 ) . mb_substr( strrchr( trim( $term_name ), ' ' ) ?: '', 1, 1 ) );
	?>

	<?php
	// ------------------------------------------------------------ timeline
	$per_page = 30;
	$paged    = max( 1, (int) get_query_var( 'paged' ) );
	$args     = array(
		'post_type'      => 'post',
		'post_status'    => 'publish',
		'posts_per_page' => $per_page,
		'paged'          => $paged,
		'orderby'        => 'date',
		'order'          => 'DESC',
	);
	if ( 'term' === $hub_type && $hub_id ) {
		$args['tax_query'] = array( array( 'taxonomy' => 'ipob_ipo', 'field' => 'term_id', 'terms' => $hub_id ) );
	} else {
		$args['meta_key']   = '_ipob_ipo_slug';
		$args['meta_value'] = (string) $meta( 'slug' ) ?: sanitize_title( $term_name ) . '-ipo';
	}
	$q     = new WP_Query( $args );
	$total = (int) $q->found_posts;
	?>
	<div id="timeline"></div>
	<div id="news"></div>
	<div class="section-title-row"><h2 class="section-title">Latest updates</h2><span class="post-meta-date"><?php echo (int) $total; ?> update<?php echo 1 === $total ? '' : 's'; ?></span></div>

	<?php if ( ! $q->have_posts() ) : ?>
		<div class="empty-state-box"><p>No updates yet. The first dated update for this issue appears here as soon as it is published.</p></div>
	<?php else : ?>
		<?php $latest = $q->posts[0]; ?>
		<div class="hero-card" style="margin-bottom:20px; border-left:4px solid var(--brand-accent);">
			<span class="badge-teal">Latest update</span>
			<h3 class="ipo-name" style="font-size:18px; margin:8px 0 6px;"><a href="<?php echo esc_url( get_permalink( $latest ) ); ?>"><?php echo esc_html( get_the_title( $latest ) ); ?></a></h3>
			<p style="font-size:14px; color:var(--text-muted); margin:0;"><?php echo esc_html( wp_trim_words( wp_strip_all_tags( '' !== $latest->post_excerpt ? $latest->post_excerpt : $latest->post_content ), 30 ) ); ?></p>
			<div class="post-meta-date" style="margin-top:6px;"><?php echo esc_html( get_the_date( 'j M Y', $latest ) ); ?></div>
		</div>

		<?php
		$groups = array();
		foreach ( $q->posts as $u ) {
			$groups[ get_the_date( 'Y-m-d', $u ) ][] = $u;
		}
		$jump   = '';
		$blocks = '';
		$n      = 0;
		foreach ( $groups as $day => $posts ) {
			$label = wp_date( 'j M Y', strtotime( $day ) );
			$jump .= '<li><a href="#day-' . esc_attr( $day ) . '">' . esc_html( $label ) . ' (' . count( $posts ) . ')</a></li>';
			$items = '';
			foreach ( $posts as $u ) {
				$items .= '<li class="ipob-tl-item"><time class="post-meta-date" datetime="' . esc_attr( get_the_date( 'c', $u ) ) . '">' . esc_html( get_the_date( 'j M Y', $u ) ) . '</time> &middot; '
					. '<strong><a href="' . esc_url( get_permalink( $u ) ) . '">' . esc_html( get_the_title( $u ) ) . '</a></strong>'
					. '<p style="margin:4px 0 0; font-size:14px; color:var(--text-muted);">' . esc_html( wp_trim_words( wp_strip_all_tags( '' !== $u->post_excerpt ? $u->post_excerpt : $u->post_content ), 24 ) ) . '</p></li>';
			}
			if ( 0 === $n ) {
				$blocks .= '<section class="ipob-tl-day" id="day-' . esc_attr( $day ) . '"><h3 class="ipob-tl-date">' . esc_html( $label ) . '</h3><ul class="ipob-tl-list" style="list-style:none; padding:0; margin:0;">' . $items . '</ul></section>';
			} else {
				$blocks .= '<details class="ipob-tl-day" id="day-' . esc_attr( $day ) . '"><summary><h3 class="ipob-tl-date" style="display:inline;">' . esc_html( $label ) . '</h3> <span class="post-meta-date">' . count( $posts ) . ' update' . ( 1 === count( $posts ) ? '' : 's' ) . '</span></summary><ul class="ipob-tl-list" style="list-style:none; padding:0; margin:0;">' . $items . '</ul></details>';
			}
			$n++;
		}
		?>
		<?php if ( is_array( $milestones ) && $milestones ) : ?>
			<section class="ipob-tl-milestones" id="timeline-milestones" style="margin:0 0 16px;">
				<h3 class="ipob-tl-date">Milestones</h3>
				<ul style="list-style:none; padding:0; margin:0; font-size:14px;">
					<?php foreach ( $milestones as $ms ) :
						$d = is_array( $ms ) ? ( $ms['date'] ?? '' ) : '';
						$l = is_array( $ms ) ? ( $ms['label'] ?? '' ) : '';
						$u = is_array( $ms ) ? ( $ms['url'] ?? '' ) : '';
						if ( '' === $l ) { continue; } ?>
						<li style="padding:6px 0; border-bottom:1px solid var(--border-light);">
							<time class="post-meta-date" datetime="<?php echo esc_attr( $d ); ?>"><?php echo esc_html( ipob_short_date( $d ) ); ?></time> &middot;
							<?php if ( $u ) : ?><a href="<?php echo esc_url( $u ); ?>"><?php echo esc_html( $l ); ?></a><?php else : ?><strong><?php echo esc_html( $l ); ?></strong><?php endif; ?>
						</li>
					<?php endforeach; ?>
				</ul>
			</section>
		<?php endif; ?>

		<nav class="ipob-tl-jump" aria-label="Jump to a date" style="margin-bottom:14px;">
			<strong style="font-size:13px;">Jump to date:</strong>
			<ul style="display:flex; flex-wrap:wrap; gap:10px; list-style:none; margin:6px 0 0; padding:0; font-size:13px;"><?php echo wp_kses_post( $jump ); ?></ul>
		</nav>
		<?php echo $blocks; // built above, every value escaped ?>

		<?php if ( $total > $per_page ) : ?>
			<nav class="pagination-wrapper" style="margin-top:18px;"><?php echo wp_kses_post( paginate_links( array( 'total' => (int) ceil( $total / $per_page ), 'current' => $paged, 'prev_text' => '← Older', 'next_text' => 'Newer →' ) ) ); ?></nav>
		<?php endif; ?>
	<?php endif; wp_reset_postdata(); ?>


	<?php if ( $logo_url || $initials ) : ?>
		<div class="ipob-hub-logo" style="display:flex; align-items:center; gap:10px; margin:0 0 14px;">
			<?php if ( $logo_url ) : ?>
				<img src="<?php echo esc_url( $logo_url ); ?>" alt="<?php echo esc_attr( $term_name . ' logo' ); ?>" width="48" height="48" loading="lazy" style="border-radius:8px; object-fit:contain; background:#fff;">
			<?php else : ?>
				<span class="ipob-initials" aria-hidden="true" style="width:48px; height:48px; border-radius:8px; display:inline-flex; align-items:center; justify-content:center; font-weight:800; background:rgba(59,130,246,.15); color:#3b82f6;"><?php echo esc_html( $initials ); ?></span>
			<?php endif; ?>
			<?php if ( $logo_source ) : ?><span class="post-meta-date">Logo: company source</span><?php endif; ?>
		</div>
	<?php endif; ?>

	<?php if ( is_string( $brief ) && '' !== $brief ) : ?>
		<section class="hero-card" id="brief" style="margin-bottom:24px;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">About <?php echo esc_html( $term_name ); ?></h2>
			<div style="font-size:15px; line-height:1.65;"><?php echo wp_kses_post( wpautop( $brief ) ); ?></div>
			<?php if ( $brief_date ) : ?><p class="post-meta-date" style="margin:8px 0 0;">Updated on <?php echo esc_html( ipob_short_date( $brief_date ) ); ?></p><?php endif; ?>
		</section>
	<?php endif; ?>

	<?php if ( is_array( $financials ) && ! empty( $financials['rows'] ) ) : ?>
		<section class="hero-card" id="financials" style="margin-bottom:24px; overflow-x:auto;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Financials (restated)</h2>
			<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
				<thead><tr><?php foreach ( (array) $financials['columns'] as $c ) : ?><th style="text-align:left; padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $c ); ?></th><?php endforeach; ?></tr></thead>
				<tbody>
				<?php foreach ( (array) $financials['rows'] as $row ) : ?>
					<tr><?php foreach ( (array) $row as $i => $cell ) : ?><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="<?php echo 0 === $i ? '' : 'tnum'; ?>"><?php echo esc_html( $cell ); ?></td><?php endforeach; ?></tr>
				<?php endforeach; ?>
				</tbody>
			</table>
			<p class="post-meta-date" style="margin:8px 0 0;">Source: RHP.</p>
		</section>
	<?php endif; ?>

	<?php if ( is_array( $objects ) && $objects ) : ?>
		<section class="hero-card" id="objects" style="margin-bottom:24px;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Objects of the issue</h2>
			<ul style="margin:0; padding-left:20px; font-size:15px; line-height:1.6;"><?php foreach ( (array) $objects as $o ) : ?><li><?php echo esc_html( is_array( $o ) ? ( $o['text'] ?? '' ) : $o ); ?></li><?php endforeach; ?></ul>
			<?php if ( is_array( $reservation ) && $reservation ) : ?>
				<h3 style="font-size:14px; font-weight:700; margin:14px 0 6px;">Reservation</h3>
				<ul style="margin:0; padding-left:20px; font-size:14px;"><?php foreach ( $reservation as $k => $v ) : ?><li><?php echo esc_html( $k . ': ' . $v ); ?></li><?php endforeach; ?></ul>
			<?php endif; ?>
		</section>
	<?php endif; ?>

	<?php if ( is_array( $documents ) && $documents ) : ?>
		<section class="hero-card" id="documents" style="margin-bottom:24px;">
			<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Documents</h2>
			<ul style="margin:0; padding-left:20px; font-size:14px; line-height:1.8;">
				<?php foreach ( $documents as $label => $url ) : ?>
					<?php if ( ! is_string( $url ) || ! preg_match( '#^https?://#i', $url ) ) { continue; } ?>
					<li><a href="<?php echo esc_url( $url ); ?>" rel="nofollow noopener" target="_blank"><?php echo esc_html( is_string( $label ) ? $label : 'Official document' ); ?></a> <span class="post-meta-date">(official source)</span></li>
				<?php endforeach; ?>
			</ul>
			<p class="post-meta-date" style="margin:8px 0 0;">Official documents are linked at their source, never copied.</p>
		</section>
	<?php endif; ?>

	<section class="hero-card" id="allotment" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Allotment</h2>
		<p style="font-size:14px;">Allotment basis is announced by the registrar after bidding closes<?php echo $close_date ? ' (' . esc_html( ipob_short_date( $close_date ) ) . ')' : ''; ?>. Check your status on the <a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>">allotment page</a>.</p>
	</section>
	<section class="hero-card" id="calculator" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Lot calculator</h2>
		<?php $upper = 0; if ( preg_match( '/(\d+(?:\.\d+)?)\s*$/', str_replace( ',', '', $price_band ), $m ) ) { $upper = (float) $m[1]; } ?>
		<?php if ( $lot_size > 0 && $upper > 0 ) : ?>
			<p style="font-size:14px;">One lot = <strong><?php echo esc_html( number_format_i18n( $lot_size ) ); ?> shares</strong> × ₹<?php echo esc_html( $upper ); ?> = <strong>₹<?php echo esc_html( number_format_i18n( $lot_size * $upper ) ); ?></strong> at the upper band.</p>
		<?php else : ?>
			<p style="font-size:14px;">The lot calculator appears once the lot size and price band are published.</p>
		<?php endif; ?>
	</section>

	<?php
	// ---------------------------------------------------------------- cost, GMP history, related IPOs (Part 3)
	$slug_base = preg_replace( '/-ipo$/', '', (string) $meta( 'slug', sanitize_title( $term_name ) ) );
	$costs     = function_exists( 'ipob_lot_costs' ) ? ipob_lot_costs( $lot_size, $price_band ) : array();
	$history   = function_exists( 'ipob_gmp_history' ) ? ipob_gmp_history( $slug_base ) : array();
	$related   = array();
	if ( class_exists( 'IPOB_Data' ) ) {
		foreach ( (array) IPOB_Data::get_merged_snapshot() as $r ) {
			if ( function_exists( 'ipob_match_key' ) && ipob_match_key( $r['name'] ?? '' ) === ipob_match_key( $term_name ) ) {
				continue;
			}
			if ( strtolower( (string) ( $r['board'] ?? '' ) ) === strtolower( (string) $hub_board ) ) {
				$related[] = $r;
			}
			if ( count( $related ) >= 4 ) {
				break;
			}
		}
	}
	?>
	<?php if ( $costs ) : ?>
	<section class="hero-card" id="cost" style="margin-bottom:24px; overflow-x:auto;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">What will it cost me?</h2>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<thead><tr><th style="text-align:left; padding:6px 8px;">Application</th><th style="text-align:left; padding:6px 8px;">Lots</th><th style="text-align:left; padding:6px 8px;">Shares</th><th style="text-align:left; padding:6px 8px;">Amount at upper band</th></tr></thead>
			<tbody>
			<?php foreach ( $costs as $c ) : ?>
				<tr><td style="padding:6px 8px;"><?php echo esc_html( $c['label'] ); ?></td><td style="padding:6px 8px;" class="tnum"><?php echo esc_html( number_format_i18n( $c['lots'] ) ); ?></td><td style="padding:6px 8px;" class="tnum"><?php echo esc_html( number_format_i18n( $c['shares'] ) ); ?></td><td style="padding:6px 8px;" class="tnum">₹<?php echo esc_html( number_format_i18n( $c['amount'] ) ); ?></td></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Computed from the lot size and the upper band. NII floors are the SEBI ICDR thresholds (Rs 2 lakh and Rs 10 lakh).</p>
	</section>
	<?php endif; ?>

	<?php if ( $history ) : ?>
	<section class="hero-card" id="gmp-history" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">GMP history (unofficial)</h2>
		<?php echo function_exists( 'ipob_gmp_sparkline' ) ? ipob_gmp_sparkline( $history ) : ''; ?>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px; margin-top:8px;">
			<thead><tr><th style="text-align:left; padding:6px 8px;">Date</th><th style="text-align:left; padding:6px 8px;">GMP</th></tr></thead>
			<tbody>
			<?php foreach ( array_slice( array_reverse( $history ), 0, 10 ) as $h ) : ?>
				<tr><td style="padding:6px 8px;"><?php echo esc_html( ipob_short_date( $h['date'] ?? '' ) ); ?></td><td style="padding:6px 8px;" class="tnum"><?php echo esc_html( '₹' . ( $h['gmp'] ?? '' ) ); ?></td></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Our own tracked quotes. Grey-market premium is unofficial and not an exchange price.</p>
	</section>
	<?php endif; ?>

	<?php if ( $related ) : ?>
	<section class="hero-card" id="related" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Related IPOs (<?php echo esc_html( 'sme' === strtolower( $hub_board ) ? 'SME' : 'Mainboard' ); ?>)</h2>
		<ul style="margin:0; padding-left:18px; line-height:1.9; font-size:14px;">
			<?php foreach ( $related as $r ) : ?>
				<li><?php echo ipob_hub_link_html( $r['name'] ?? '', $r['slug'] ?? '' ); ?> <span class="post-meta-date"><?php echo esc_html( ipob_status_label( $r ) ); ?></span></li>
			<?php endforeach; ?>
		</ul>
	</section>
	<?php endif; ?>

	<?php
	// ---------------------------------------------------------------- Part 3 extras, hidden when their data is missing
	$strengths = $get( 'strengths' );
	$risks     = $get( 'risks' );
	$valuation = $get( 'valuation' );
	$kpi       = $get( 'kpi' );
	$lead      = (string) $meta( 'lead_manager', '' );
	$peers     = $get( 'peers' );
	?>
	<?php if ( ( is_array( $strengths ) && $strengths ) || ( is_array( $risks ) && $risks ) ) : ?>
	<section class="hero-card" style="margin-bottom:24px; display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:18px;">
		<?php if ( is_array( $strengths ) && $strengths ) : ?>
		<div id="strengths"><h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Strengths</h2>
			<ul style="margin:0; padding-left:18px; font-size:14px; line-height:1.7;"><?php foreach ( $strengths as $v ) : ?><li><?php echo esc_html( is_array( $v ) ? ( $v['text'] ?? '' ) : $v ); ?></li><?php endforeach; ?></ul></div>
		<?php endif; ?>
		<?php if ( is_array( $risks ) && $risks ) : ?>
		<div id="risks"><h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Risks</h2>
			<ul style="margin:0; padding-left:18px; font-size:14px; line-height:1.7;"><?php foreach ( $risks as $v ) : ?><li><?php echo esc_html( is_array( $v ) ? ( $v['text'] ?? '' ) : $v ); ?></li><?php endforeach; ?></ul></div>
		<?php endif; ?>
	</section>
	<?php endif; ?>

	<?php if ( ( is_array( $valuation ) && $valuation ) || ( is_array( $kpi ) && $kpi ) ) : ?>
	<section class="hero-card" id="valuation" style="margin-bottom:24px; overflow-x:auto;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Valuation and KPIs</h2>
		<table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
			<tbody>
			<?php foreach ( array_merge( (array) $valuation, (array) $kpi ) as $k => $v ) : if ( is_array( $v ) ) { $v = $v['value'] ?? ''; } ?>
				<?php if ( '' === (string) $v ) { continue; } ?>
				<tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $k ); ?></td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="tnum"><?php echo esc_html( (string) $v ); ?></td></tr>
			<?php endforeach; ?>
			</tbody>
		</table>
		<p class="post-meta-date" style="margin:8px 0 0;">Source: RHP, when stated.</p>
	</section>
	<?php endif; ?>

	<?php if ( $lead ) : ?><p id="lead-manager" class="post-meta-date" style="margin:0 0 14px;">Lead manager: <?php echo esc_html( $lead ); ?></p><?php endif; ?>

	<?php if ( is_array( $peers ) && $peers ) : ?>
	<section class="hero-card" id="peers" style="margin-bottom:24px;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Peers</h2>
		<ul style="margin:0; padding-left:18px; line-height:1.9; font-size:14px;"><?php foreach ( $peers as $peer ) : ?><li><?php echo ipob_hub_link_html( is_array( $peer ) ? ( $peer['name'] ?? '' ) : $peer ); ?></li><?php endforeach; ?></ul>
	</section>
	<?php endif; ?>

	<?php
	$faq = array();
	if ( '' !== $price_band || $lot_size > 0 ) {
		$faq[] = array( 'q' => 'What is the price band and lot size?', 'a' => ( '' !== $price_band ? 'The price band is ' . $price_band . ' per share' : 'The price band is yet to be announced' ) . ( $lot_size > 0 ? ', and one lot is ' . number_format_i18n( $lot_size ) . ' shares.' : '.' ) );
	}
	if ( '' !== $open_date && '' !== $close_date ) {
		$faq[] = array( 'q' => 'When does the issue open and close?', 'a' => 'Bidding runs ' . ipob_short_date( $open_date ) . ' to ' . ipob_short_date( $close_date ) . '.' );
	}
	if ( '' !== $listing_date ) {
		$faq[] = array( 'q' => 'When does it list?', 'a' => 'The expected listing date is ' . ipob_short_date( $listing_date ) . '.' );
	}
	if ( '' !== (string) $f( 'allotment_date' ) ) {
		$faq[] = array( 'q' => 'When is allotment finalised?', 'a' => 'Allotment is expected around ' . ipob_short_date( (string) $f( 'allotment_date' ) ) . '.' );
	}
	$faq[] = array( 'q' => 'How do I apply?', 'a' => 'Apply through your UPI-enabled bank app or ASBA with your broker; the application money is blocked in your account and debited only after allotment is finalised.' );
	$faq[] = array( 'q' => 'Is the GMP official?', 'a' => 'No. The grey-market premium is quoted outside the exchanges and is not regulated; it is not a forecast of the listing price.' );
	$faq[] = array( 'q' => 'What is the minimum application?', 'a' => ( $lot_size > 0 ? 'One lot of ' . number_format_i18n( $lot_size ) . ' shares is the smallest application the exchanges accept.' : 'The minimum application size is not published yet.' ) );
	$lead_val = (string) $f( 'registrar', $f( 'lead_manager', '' ) );
	$faq[] = array( 'q' => 'Who is the lead manager and registrar?', 'a' => '' !== $lead_val ? ( 'The lead manager is ' . $lead_val . ', and the registrar will handle the allotment and refunds.' ) : 'The lead manager and registrar details are published in the RHP.' );
	$faq[] = array( 'q' => 'How do I check allotment status?', 'a' => 'After allotment is finalised, check your status on the <a href="' . esc_url( home_url( '/check-allotment/' ) ) . '">allotment status page</a> on IPO Bulletin.' );
	$faq[] = array( 'q' => 'SME vs Mainboard — what is the difference?', 'a' => 'SME IPOs list on the NSE Emerge or BSE SME platform with lower compliance costs; Mainboard IPOs list on the main NSE or BSE exchange. Both are real shares with the same allotment process.' );
	$faq[] = array( 'q' => 'How is this page kept current?', 'a' => 'Exchange data and the grey-market snapshot refresh automatically through the day, and every dated update is listed above, newest first.' );
	?>
	<!-- FAQ -->
	<div class="hero-card" style="margin:24px 0;">
		<h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Frequently asked questions</h2>
		<?php foreach ( $faq as $q ) : ?>
		<details><summary><strong><?php echo esc_html( $q['q'] ); ?></strong></summary><p><?php echo wp_kses_post( $q['a'] ); ?></p></details>
		<?php endforeach; ?>
	</div>

	<?php if ( function_exists( 'ipob_hub_faq_json_ld' ) ) : ?>
	<?php echo ipob_hub_faq_json_ld( $faq ); ?>
	<?php endif; ?>

	<?php
	// Glossary chips (Part 4.10): link any glossary term found in the term name or brief
	if ( function_exists( 'ipob_hub_glossary_chips' ) && ! empty( $brief ) ) {
		echo ipob_hub_glossary_chips( $term_name . ' ' . $brief, array(
			'GMP' => 'Grey Market Premium',
			'ASBA' => 'Application Supported by Blocked Amount',
			'UPI' => 'Unified Payments Interface',
			'RHP' => 'Red Herring Prospectus',
			'DRHP' => 'Draft Red Herring Prospectus',
			'face value' => 'Face Value of a Share',
			'allotment' => 'IPO Allotment Process',
			'bidding' => 'IPO Bidding Process',
			'lot size' => 'Lot Size in IPOs',
			'issue size' => 'Issue Size of an IPO',
		) );
	}
	?>
		<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>">allotment status</a>,
		<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>">GMP updates</a> and
		<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">listed IPOs</a>.</p>
	<p style="font-size:12px; color:var(--text-muted);">Updates to this page are written and published automatically by IPO Bulletin.</p>
	<p style="font-size:12px; color:var(--text-muted);">Information, not investment advice. IPO Bulletin is not registered with SEBI as an Investment Adviser or Research Analyst. The GMP is unofficial; it is not a forecast of the listing price.</p>

	<?php if ( 'term' === $hub_type ) { comments_template(); } ?>
</main>
<?php
$schema = array_filter( array(
	'@context'    => 'https://schema.org',
	'@type'       => 'Event',
	'name'        => $h1,
	'url'         => ( 'term' === $hub_type && $hub_id ) ? get_term_link( $hub_id, 'ipob_ipo' ) : get_permalink( $hub_id ),
	'description' => 'Dates, price band, lot size, unofficial GMP, subscription and allotment updates for ' . $term_name . '.',
	'startDate'   => $open_date ?: null,
	'endDate'     => $close_date ?: null,
	'eventStatus' => 'https://schema.org/EventScheduled',
) );
echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
get_footer();
