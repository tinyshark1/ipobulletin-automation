<?php
/**
 * Data Use Notice (ipob-mail 2.0.1) at /email/data-use/.
 *
 * A virtual, indexable page explaining what the sign-up collects and what each consent box allows.
 * It is linked from both consent sentences on the form and from the welcome email footer.
 *
 * NEEDS LEGAL REVIEW before relying on the "share or sell" wording: this is a plain-language
 * description written by the site team, not legal advice.
 *
 * @package ipob-mail
 */

defined( 'ABSPATH' ) || exit;

const IPOB_MAIL_DATA_USE_VERSION = '2026-10-24c';

/** The notice body (rendered inside the theme header/footer). */
function ipob_mail_data_use_html() {
	$privacy = esc_url( ipob_mail_privacy_url() );
	$contact = esc_url( home_url( '/contact-us/' ) );
	$griev   = esc_html( IPOB_MAIL_GRIEVANCE );

	$section = function ( $title, $body ) {
		return '<section class="ipob-du-card"><h2>' . esc_html( $title ) . '</h2><p>' . $body . '</p></section>';
	};

	return '<style>'
		. '.ipob-du{--ipob-tx:var(--text-main,#0f172a);--ipob-mu:var(--text-muted,#475569);--ipob-bg:var(--bg-surface,#fff);'
		. '--ipob-bd:var(--border-color,#e2e8f0);--ipob-ac:var(--brand-accent,#0d9488);'
		. 'max-width:760px;margin:0 auto;padding:32px 16px 56px;color:var(--ipob-tx);'
		. 'font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;line-height:1.7}'
		. '.ipob-du h1{font-size:clamp(24px,5vw,32px);line-height:1.2;margin:0 0 6px;font-weight:800;letter-spacing:-.02em}'
		. '.ipob-du-meta{color:var(--ipob-mu);font-size:13px;margin:0 0 24px}'
		. '.ipob-du-card{background:var(--ipob-bg);border:1px solid var(--ipob-bd);border-radius:12px;padding:18px 20px;margin:0 0 14px}'
		. '.ipob-du-card h2{font-size:16px;margin:0 0 8px;font-weight:700}'
		. '.ipob-du-card p{margin:0;font-size:16px}'
		. '.ipob-du a{color:var(--ipob-ac);text-decoration:underline}'
		. '.ipob-du-foot{color:var(--ipob-mu);font-size:14px;margin-top:22px}'
		. '@media(max-width:640px){.ipob-du{padding:22px 14px 44px}.ipob-du-card p{font-size:15px}}'
		. '</style>'
		. '<main class="ipob-du">'
		. '<h1>Data Use Notice</h1>'
		. '<p class="ipob-du-meta">Version ' . esc_html( IPOB_MAIL_DATA_USE_VERSION ) . '</p>'
		. $section(
			'What we collect',
			'Your email address; the consent you gave, with its date, time and the page where you gave it; a one-way '
			. 'scrambled form of your network address for abuse prevention; and your choices (subscribed, unsubscribed, '
			. 'partner sharing yes or no). We do not collect passwords.'
		)
		. $section(
			'Why we use it',
			'(1) To send you the IPO Bulletin Morning Brief and other emails you asked for. (2) To send you promotions '
			. 'and sponsored offers from IPO Bulletin and its advertisers inside our own emails. (3) To measure and improve '
			. 'our emails and site. (4) Only if you clicked “Yes, include me” after subscribing: to share or sell your email '
			. 'address and sign-up details to selected partners and advertisers so they can contact you with their offers. '
			. 'Nothing is shared or sold before that click, and subscribing does not include you in partner offers.'
		)
		. $section(
			'Partner sharing is optional, and you can stop it',
			'Signing up does not share your details with anyone. After you subscribe we offer a separate, optional '
			. 'opt-in (“Want offers from our partners too?”). If you never click it, nothing is shared. If you do, you can '
			. 'stop at any time with the one-click <a href="' . esc_url( home_url( '/email/partners/' ) ) . '">Stop partner '
			. 'sharing</a> link in any IPO Bulletin email, or by writing to the grievance address below. Our emails carry '
			. 'that link in the footer.'
		)
		. $section(
			'Who can see it',
			'Our service providers who help us run the site and send email, under contract. Selected partners and '
			. 'advertisers, only if you clicked the partner opt-in. Authorities, where the law requires it. We do not use your '
			. 'data for any purpose that is not listed on this page; if we add one, we will update this page, change its '
			. 'version, and ask for your consent again where the law requires.'
		)
		. $section(
			'How long we keep it',
			'Until you unsubscribe or ask us to delete it, plus the time the law requires us to keep proof of your consent.'
		)
		. $section(
			'Your choices and rights',
			'Unsubscribe in one click from any email. You can withdraw the partner-sharing consent at any time by writing '
			. 'to us. You can ask to see, correct or erase your data. Contact: the grievance address of the Grievance Officer '
			. 'listed in our Privacy Policy — <a href="mailto:' . $griev . '">' . $griev . '</a>. You can also use our '
			. '<a href="' . $contact . '">Contact page</a>.'
		)
		. $section( 'Age', 'You must be 18 or older to subscribe.' )
		. '<p class="ipob-du-foot">This notice is part of our <a href="' . $privacy . '">Privacy Policy</a>. '
		. 'Last updated 24 Oct 2026.</p>'
		. '</main>';
}

/** Serve /email/data-use/. Indexable, short cache. */
add_action(
	'template_redirect',
	function () {
		if ( is_admin() ) {
			return;
		}
		$path = trim( (string) wp_parse_url( isset( $_SERVER['REQUEST_URI'] ) ? wp_unslash( $_SERVER['REQUEST_URI'] ) : '', PHP_URL_PATH ), '/' );
		if ( 'email/data-use' !== $path ) {
			return;
		}

		// Indexable and cacheable, but still a virtual page WordPress does not know about.
		// 2.0.5: actually send the headers the helper returns (the index,follow line was never sent).
		foreach ( ipob_mail_virtual_page_setup( 'Data Use Notice - IPO Bulletin', 'index, follow', false ) as $header_line ) {
			header( $header_line );
		}
		header( 'Cache-Control: public, max-age=300' );
		do_action( 'litespeed_control_set_ttl', 300 );

		get_header();
		echo ipob_mail_data_use_html(); // phpcs:ignore WordPress.Security.EscapeOutput -- escaped in the builder
		get_footer();
		exit;
	},
	2
);
