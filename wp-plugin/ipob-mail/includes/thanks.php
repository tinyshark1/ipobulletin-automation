<?php
/**
 * Thank-you page for the newsletter (ipob-mail 2.0.1) at /email/thanks/.
 *
 * A virtual page: nothing is created in WordPress. It renders inside the theme's real header and
 * footer so the logo and menu stay visible, is noindexed and never cached, and never contains an
 * address (the sign-up redirect carries no query string at all).
 *
 * @package ipob-mail
 */

defined( 'ABSPATH' ) || exit;

/** The three newest published posts, or an empty array. */
function ipob_mail_thanks_recent_posts( $n = 3 ) {
	$posts = get_posts(
		array(
			'numberposts' => (int) $n,
			'post_status' => 'publish',
			'post_type'   => 'post',
		)
	);
	return is_array( $posts ) ? $posts : array();
}

/** True when the visitor should get the neutral copy (suppressed or unsubscribed address). */
function ipob_mail_thanks_is_neutral() {
	$state = isset( $_GET['state'] ) ? sanitize_key( wp_unslash( $_GET['state'] ) ) : '';
	return 'neutral' === $state;
}

/** The body of the page (everything between the theme header and footer). */
function ipob_mail_thanks_html( $neutral = false ) {
	$recent = ipob_mail_thanks_recent_posts( 3 );

	$items = '';
	foreach ( $recent as $post ) {
		$items .= '<li><a href="' . esc_url( get_permalink( $post->ID ) ) . '">'
			. esc_html( get_the_title( $post->ID ) ) . '</a></li>';
	}

	$while_here = '';
	if ( '' !== $items ) {
		$while_here = '<section class="ipob-thanks-card">'
			. '<h2>While you are here</h2>'
			. '<ul class="ipob-thanks-list">' . $items . '</ul>'
			. '<p class="ipob-thanks-actions">'
			. '<a class="ipob-thanks-btn" href="' . esc_url( home_url( '/upcoming-ipos/' ) ) . '">Upcoming IPOs</a>'
			. '<a class="ipob-thanks-btn ipob-thanks-btn-ghost" href="' . esc_url( home_url( '/ipo-calendar/' ) ) . '">IPO calendar</a>'
			. '</p></section>';
	}

	if ( $neutral ) {
		return '<style>'
			. '.ipob-thanks{max-width:640px;margin:0 auto;padding:32px 16px 56px;color:var(--text-main,#0f172a);'
			. 'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.65}'
			. '.ipob-thanks h1{font-size:clamp(24px,5vw,32px);line-height:1.2;margin:0 0 14px;font-weight:800}'
			. '.ipob-thanks p{margin:0 0 16px;font-size:17px}'
			. '.ipob-thanks-close{color:var(--text-muted,#475569);font-size:15px}'
			. '.ipob-thanks a{color:var(--brand-accent,#0d9488);text-decoration:underline}'
			. '</style>'
			. '<main class="ipob-thanks">'
			. '<h1>Thanks.</h1>'
			. '<p>If this address can receive our emails, you will hear from us shortly.</p>'
			. '<p class="ipob-thanks-close">Questions or ideas? Tell us on the <a href="'
			. esc_url( home_url( '/contact-us/' ) ) . '">Contact page</a>.</p>'
			. '</main>';
	}

	return '<style>'
		. '.ipob-thanks{--ipob-tx:var(--text-main,#0f172a);--ipob-mu:var(--text-muted,#475569);'
		. '--ipob-bg:var(--bg-surface,#fff);--ipob-bd:var(--border-color,#e2e8f0);--ipob-ac:var(--brand-accent,#0d9488);'
		. 'max-width:640px;margin:0 auto;padding:32px 16px 56px;color:var(--ipob-tx);'
		. 'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.65}'
		. '.ipob-thanks-label{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;'
		. 'color:var(--ipob-ac);border:1px solid var(--ipob-ac);border-radius:999px;padding:4px 10px;margin-bottom:14px}'
		. '.ipob-thanks h1{font-size:clamp(24px,5vw,34px);line-height:1.2;margin:0 0 14px;font-weight:800;letter-spacing:-.02em}'
		. '.ipob-thanks p{margin:0 0 16px;font-size:17px}'
		. '.ipob-thanks-card{background:var(--ipob-bg);border:1px solid var(--ipob-bd);border-radius:12px;padding:20px;margin:0 0 18px}'
		. '.ipob-thanks-card h2{font-size:17px;margin:0 0 8px;font-weight:700}'
		. '.ipob-thanks-card p:last-child{margin-bottom:0}'
		. '.ipob-thanks-list{margin:0;padding-left:20px}.ipob-thanks-list li{margin:0 0 8px;font-size:16px}'
		. '.ipob-thanks-list a{color:var(--ipob-ac);text-decoration:underline}'
		. '.ipob-thanks-actions{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 0!important}'
		. '.ipob-thanks-btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 18px;'
		. 'border-radius:10px;background:var(--ipob-ac);color:#fff!important;font-weight:700;text-decoration:none;font-size:15px}'
		. '.ipob-thanks-btn-ghost{background:transparent;color:var(--ipob-ac)!important;border:1px solid var(--ipob-ac)}'
		. '.ipob-thanks-close{color:var(--ipob-mu);font-size:15px}'
		. '@media(max-width:640px){.ipob-thanks{padding:22px 14px 44px}.ipob-thanks p{font-size:16px}}'
		. '</style>'
		. '<main class="ipob-thanks">'
		. '<span class="ipob-thanks-label">Subscription confirmed</span>'
		. '<h1>You&rsquo;re in. Welcome to IPO Bulletin.</h1>'
		. '<p>Thank you for trusting us with your inbox. Every new reader helps a young, independent IPO desk grow, '
		. 'and we don&rsquo;t take that lightly.</p>'
		. '<section class="ipob-thanks-card"><h2>What lands in your inbox</h2>'
		. '<p>The Morning Brief on weekday mornings at about 07:30 IST: what opens, what lists, what moves. '
		. 'Plain-English explainers with no jargon and no hype. Honest numbers with their sources, and grey-market '
		. 'data always labelled unofficial.</p></section>'
		. '<section class="ipob-thanks-card"><h2>Our promise</h2>'
		. '<p>We send you IPO Bulletin emails, and only share your details with partners if you ticked the second box. '
		. 'You can leave or withdraw in one click from any email. Nothing we publish is investment advice. '
		. 'Details in our <a href="' . esc_url( home_url( '/email/data-use/' ) ) . '">Data Use Notice</a>.</p></section>'
		. '<section class="ipob-thanks-card"><h2>Do this now (30 seconds)</h2>'
		. '<p>Open our welcome email (check Spam or Promotions) and move it to your Primary inbox, so tomorrow&rsquo;s '
		. 'Brief lands where you will see it.</p></section>'
		. $while_here
		. '<p class="ipob-thanks-close">Questions or ideas? Tell us on the <a href="'
		. esc_url( home_url( '/contact-us/' ) ) . '">Contact page</a>.</p>'
		. '</main>';
}

/** Serve /email/thanks/ inside the theme. */
add_action(
	'template_redirect',
	function () {
		if ( is_admin() ) {
			return;
		}
		$path = trim( (string) wp_parse_url( isset( $_SERVER['REQUEST_URI'] ) ? wp_unslash( $_SERVER['REQUEST_URI'] ) : '', PHP_URL_PATH ), '/' );
		if ( 'email/thanks' !== $path ) {
			return;
		}

		nocache_headers();
		header( 'X-Robots-Tag: noindex, nofollow' );
		do_action( 'litespeed_control_set_nocache', 'ipob-mail thank-you' );

		status_header( 200 );
		get_header();
		echo ipob_mail_thanks_html( ipob_mail_thanks_is_neutral() ); // phpcs:ignore WordPress.Security.EscapeOutput -- built with esc_* above
		get_footer();
		exit;
	},
	2
);
