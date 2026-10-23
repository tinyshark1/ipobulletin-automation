<?php
/**
 * Thank-you page for the newsletter (ipob-mail 2.0.3) at /email/thanks/.
 *
 * A virtual page: nothing is created in WordPress. It renders inside the theme's real header and
 * footer, is noindexed, never cached, and never contains an address. The optional partner opt-in
 * lives here as a separate, deliberate click (POST with a signed, non-guessable key), never on the
 * sign-up form.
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

/** The subscriber this page may offer the partner opt-in to, or null. */
function ipob_mail_thanks_partner_record() {
	$key = isset( $_GET['k'] ) ? sanitize_text_field( wp_unslash( $_GET['k'] ) ) : '';
	$sig = isset( $_GET['t'] ) ? sanitize_text_field( wp_unslash( $_GET['t'] ) ) : '';
	if ( '' === $key || '' === $sig || ! function_exists( 'ipob_mail_partners_find' ) ) {
		return null;
	}
	return ipob_mail_partners_find( $key, $sig );
}

/** The shared stylesheet: gradient hero, pulsing badge, CSS confetti, tiles. No external assets. */
function ipob_mail_thanks_css() {
	return '<style>'
		. '.ipob-t{--ipob-tx:var(--text-main,#0f172a);--ipob-mu:var(--text-muted,#475569);'
		. '--ipob-bg:var(--bg-surface,#fff);--ipob-bd:var(--border-color,#e2e8f0);--ipob-ac:var(--brand-accent,#0d9488);'
		. 'max-width:760px;margin:0 auto;padding:0 16px 56px;color:var(--ipob-tx);'
		. 'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.65}'
		. '.ipob-t-hero{position:relative;overflow:hidden;border-radius:20px;padding:34px 24px 30px;margin:18px 0 22px;text-align:center;'
		. 'background:linear-gradient(135deg,#0f766e 0%,#0d9488 45%,#1e3a8a 100%);color:#f8fafc}'
		. '.ipob-t-label{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;'
		. 'background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:5px 12px;margin-bottom:14px}'
		. '.ipob-t-check{width:64px;height:64px;margin:0 auto 12px;border-radius:50%;background:#5eead4;color:#06302b;'
		. 'display:flex;align-items:center;justify-content:center;font-size:32px;font-weight:900;'
		. 'box-shadow:0 0 0 8px rgba(94,234,212,.22);animation:ipobBadge 2.4s ease-in-out infinite}'
		. '@keyframes ipobBadge{0%,100%{transform:scale(1);box-shadow:0 0 0 8px rgba(94,234,212,.22)}'
		. '50%{transform:scale(1.05);box-shadow:0 0 0 14px rgba(94,234,212,.12)}}'
		. '.ipob-t-hero h1{margin:0 0 10px;font-size:clamp(28px,6vw,40px);line-height:1.15;font-weight:900;letter-spacing:-.02em}'
		. '.ipob-t-hero p{margin:0 auto;max-width:34em;font-size:17px;color:rgba(248,250,252,.92)}'
		. '.ipob-t-confetti{position:absolute;inset:0;pointer-events:none;overflow:hidden}'
		. '.ipob-t-confetti i{position:absolute;top:-12px;width:8px;height:14px;border-radius:2px;opacity:.9;'
		. 'animation:ipobFall 3.4s linear infinite}'
		. '.ipob-t-confetti i:nth-child(1){left:8%;background:#5eead4;animation-delay:.1s}'
		. '.ipob-t-confetti i:nth-child(2){left:22%;background:#fde68a;animation-delay:.9s}'
		. '.ipob-t-confetti i:nth-child(3){left:38%;background:#f8fafc;animation-delay:.4s}'
		. '.ipob-t-confetti i:nth-child(4){left:55%;background:#5eead4;animation-delay:1.4s}'
		. '.ipob-t-confetti i:nth-child(5){left:71%;background:#fca5a5;animation-delay:.6s}'
		. '.ipob-t-confetti i:nth-child(6){left:86%;background:#fde68a;animation-delay:1.1s}'
		. '@keyframes ipobFall{0%{transform:translateY(-10px) rotate(0);opacity:0}12%{opacity:.95}'
		. '100%{transform:translateY(320px) rotate(240deg);opacity:0}}'
		. '.ipob-t-tiles{display:grid;grid-template-columns:1fr;gap:12px;margin:0 0 20px}'
		. '.ipob-t-tile{background:var(--ipob-bg);border:1px solid var(--ipob-bd);border-radius:14px;padding:16px 18px}'
		. '.ipob-t-tile b{display:block;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--ipob-ac);margin-bottom:4px}'
		. '.ipob-t-tile span{display:block;font-size:15px;color:var(--ipob-tx)}'
		. '.ipob-t-card{background:var(--ipob-bg);border:1px solid var(--ipob-bd);border-radius:14px;padding:18px 20px;margin:0 0 14px}'
		. '.ipob-t-card h2{font-size:17px;margin:0 0 8px;font-weight:800}'
		. '.ipob-t-card p{margin:0 0 12px;font-size:16px}'
		. '.ipob-t-card p:last-child{margin-bottom:0}'
		. '.ipob-t-list{margin:0;padding-left:20px}.ipob-t-list li{margin:0 0 8px;font-size:16px}'
		. '.ipob-t a{color:var(--ipob-ac);text-decoration:underline}'
		. '.ipob-t-actions{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 0}'
		. '.ipob-t-btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 20px;'
		. 'border-radius:10px;background:var(--ipob-ac);color:#fff!important;font-weight:800;text-decoration:none;font-size:15px;border:0;cursor:pointer}'
		. '.ipob-t-btn-ghost{background:transparent;color:var(--ipob-ac)!important;border:1.5px solid var(--ipob-ac)}'
		. '.ipob-t-optin{border:1.5px dashed var(--ipob-ac);background:rgba(13,148,136,.06)}'
		. '.ipob-t-optin form{display:inline}'
		. '.ipob-t-optin .ipob-t-btn{background:#0f766e}'
		. '.ipob-t-dismiss{display:inline-block;margin-left:12px;font-size:14px;color:var(--ipob-mu)!important}'
		. '.ipob-t-close{color:var(--ipob-mu);font-size:15px}'
		. '@media(min-width:640px){.ipob-t-tiles{grid-template-columns:repeat(3,1fr)}.ipob-t-hero{padding:44px 32px 38px}}'
		. '@media(prefers-color-scheme:dark){.ipob-t{--ipob-tx:#e2e8f0;--ipob-mu:#94a3b8;--ipob-bg:#111a2e;--ipob-bd:#1e293b}'
		. '.ipob-t-card,.ipob-t-tile{background:#111a2e}}'
		. '@media(prefers-reduced-motion:reduce){.ipob-t-check{animation:none}'
		. '.ipob-t-confetti{display:none}'
		. '.ipob-t-confetti i{animation:none}}'
		. '</style>';
}

/** The body of the page (everything between the theme header and footer). */
function ipob_mail_thanks_html( $neutral = false, $partner_record = null ) {

	if ( $neutral ) {
		return ipob_mail_thanks_css()
			. '<main class="ipob-t">'
			. '<div class="ipob-t-card" style="margin-top:18px">'
			. '<h1 style="font-size:clamp(24px,5vw,32px);margin:0 0 12px">Thanks.</h1>'
			. '<p>If this address can receive our emails, you will hear from us shortly.</p>'
			. '<p class="ipob-t-close">Questions or ideas? Tell us on the <a href="'
			. esc_url( home_url( '/contact-us/' ) ) . '">Contact page</a>.</p>'
			. '</div></main>';
	}

	$recent = ipob_mail_thanks_recent_posts( 3 );
	$items  = '';
	foreach ( $recent as $post ) {
		$items .= '<li><a href="' . esc_url( get_permalink( $post->ID ) ) . '">'
			. esc_html( get_the_title( $post->ID ) ) . '</a></li>';
	}

	// 2.0.6: the page only promises a welcome email when one was really sent.
	$welcome_state = isset( $_GET['w'] ) ? sanitize_key( wp_unslash( (string) $_GET['w'] ) ) : '';
	$welcome_sent  = ( 'sent' === $welcome_state );

	$while_here = '';
	if ( '' !== $items ) {
		$while_here = '<section class="ipob-t-card">'
			. '<h2>Fresh from the desk</h2>'
			. '<ul class="ipob-t-list">' . $items . '</ul>'
			. '<p class="ipob-t-actions">'
			. '<a class="ipob-t-btn" href="' . esc_url( home_url( '/upcoming-ipos/' ) ) . '">Upcoming IPOs</a>'
			. '<a class="ipob-t-btn ipob-t-btn-ghost" href="' . esc_url( home_url( '/ipo-calendar/' ) ) . '">IPO calendar</a>'
			. '</p></section>';
	}

	// Optional partner opt-in: a separate click, only for a record we can verify, never on the form.
	$optin = '';
	if ( $partner_record && function_exists( 'ipob_mail_partners_opted_in' ) && ! ipob_mail_partners_opted_in( $partner_record ) ) {
		$key   = (string) get_post_meta( $partner_record->ID, '_ipob_partners_key', true );
		$optin = '<section class="ipob-t-card ipob-t-optin">'
			. '<h2>Want offers from our partners too? (optional)</h2>'
			. '<p>' . esc_html( ipob_mail_sub_partners_text() ) . '</p>'
			. '<form method="post" action="' . esc_url( home_url( '/email/partners/' ) ) . '">'
			. '<input type="hidden" name="k" value="' . esc_attr( $key ) . '">'
			. '<input type="hidden" name="t" value="' . esc_attr( ipob_mail_partners_sig( $key ) ) . '">'
			. '<input type="hidden" name="ipob_partners_action" value="yes">'
			. '<button type="submit" class="ipob-t-btn">Yes, include me</button>'
			. '<a class="ipob-t-dismiss" href="' . esc_url( home_url( '/email/thanks/' ) ) . '">No thanks</a>'
			. '</form></section>';
	}

	return ipob_mail_thanks_css()
		. '<main class="ipob-t">'
		. '<section class="ipob-t-hero">'
		. '<div class="ipob-t-confetti" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>'
		. '<span class="ipob-t-label">Subscription confirmed</span>'
		. '<div class="ipob-t-check" aria-hidden="true">&#10003;</div>'
		. '<h1>You&rsquo;re in!</h1>'
		. '<p>Welcome to IPO Bulletin. Thank you for trusting us with your inbox &mdash; every new reader helps a '
		. 'young, independent IPO desk grow.</p>'
		. '</section>'
		. '<div class="ipob-t-tiles">'
		. '<div class="ipob-t-tile"><b>07:30 Brief</b><span>Every morning at about 07:30 IST: what opens, what lists, what moves.</span></div>'
		. '<div class="ipob-t-tile"><b>Grey-market moves</b><span>GMP shifts with their sources, always labelled unofficial.</span></div>'
		. '<div class="ipob-t-tile"><b>Allotment links</b><span>Straight to the registrar the day allotment lands.</span></div>'
		. '</div>'
		. ( $welcome_sent
			? '<section class="ipob-t-card">'
				. '<h2>Do this now (30 seconds)</h2>'
				. '<p>Open our welcome email (check Spam or Promotions) and move it to your Primary inbox, so '
				. 'tomorrow&rsquo;s Brief lands where you will see it.</p></section>'
			: '<section class="ipob-t-card">'
				. '<h2>What happens next</h2>'
				. '<p>Your address is on the list. If our welcome email does not reach you within a few minutes, '
				. 'tell us on the <a href="' . esc_url( home_url( '/contact-us' ) ) . '">Contact page</a> and we will '
				. 'add you by hand.</p></section>' )
		. $optin
		. $while_here
		. '<section class="ipob-t-card"><h2>Our promise</h2>'
		. '<p>We send you IPO Bulletin emails, and only share your details with partners if you opt in. '
		. 'You can leave or withdraw in one click from any email. Nothing we publish is investment advice. '
		. 'Details in our <a href="' . esc_url( home_url( '/email/data-use/' ) ) . '">Data Use Notice</a>.</p></section>'
		. '<p class="ipob-t-close">Questions or ideas? Tell us on the <a href="'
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

		// The URL may carry the signed partner key, so keep it out of any Referer header.
		$no_referrer = isset( $_GET['k'] ) || isset( $_GET['t'] );
		foreach ( ipob_mail_virtual_page_setup( 'Welcome to IPO Bulletin', 'noindex, nofollow', $no_referrer ) as $header_line ) {
			header( $header_line );
		}
		nocache_headers();
		do_action( 'litespeed_control_set_nocache', 'ipob-mail thank-you' );

		get_header();
		echo ipob_mail_thanks_html( ipob_mail_thanks_is_neutral(), ipob_mail_thanks_partner_record() ); // phpcs:ignore WordPress.Security.EscapeOutput -- escaped in the builder
		get_footer();
		exit;
	},
	2
);
