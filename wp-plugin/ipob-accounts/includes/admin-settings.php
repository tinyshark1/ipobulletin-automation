<?php
/**
 * IPOB Reader Accounts - Admin Settings & Audit Log Viewer
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Register admin menu.
 */
add_action( 'admin_menu', 'ipob_accounts_register_admin_menu' );

function ipob_accounts_register_admin_menu() {
	add_options_page(
		__( 'IPOB Reader Accounts & Security', 'ipob-accounts' ),
		__( 'IPOB Accounts', 'ipob-accounts' ),
		'manage_options',
		'ipob-accounts-settings',
		'ipob_accounts_render_settings_page'
	);
}

/**
 * Register settings.
 */
add_action( 'admin_init', 'ipob_accounts_register_settings' );

function ipob_accounts_register_settings() {
	register_setting( 'ipob_accounts_options_group', 'ipob_accounts_settings', 'ipob_accounts_sanitize_settings' );

	add_settings_section(
		'ipob_accounts_turnstile_section',
		__( 'Cloudflare Turnstile Bot Protection (Free)', 'ipob-accounts' ),
		function () {
			echo '<p>' . esc_html__( 'Add your Cloudflare Turnstile keys to protect reader sign-ups from automated bot scripts without annoying CAPTCHAs.', 'ipob-accounts' ) . '</p>';
		},
		'ipob-accounts-settings'
	);

	add_settings_field(
		'turnstile_site_key',
		__( 'Turnstile Site Key', 'ipob-accounts' ),
		'ipob_accounts_field_site_key',
		'ipob-accounts-settings',
		'ipob_accounts_turnstile_section'
	);

	add_settings_field(
		'turnstile_secret_key',
		__( 'Turnstile Secret Key', 'ipob-accounts' ),
		'ipob_accounts_field_secret_key',
		'ipob-accounts-settings',
		'ipob_accounts_turnstile_section'
	);
}

function ipob_accounts_sanitize_settings( $input ) {
	$output = array();
	$output['turnstile_site_key']   = sanitize_text_field( trim( $input['turnstile_site_key'] ?? '' ) );
	$output['turnstile_secret_key'] = sanitize_text_field( trim( $input['turnstile_secret_key'] ?? '' ) );
	return $output;
}

function ipob_accounts_field_site_key() {
	$options  = get_option( 'ipob_accounts_settings', array() );
	$site_key = $options['turnstile_site_key'] ?? '';
	echo '<input type="text" name="ipob_accounts_settings[turnstile_site_key]" value="' . esc_attr( $site_key ) . '" class="regular-text" placeholder="0x4AAAAAA...">';
	echo '<p class="description">Public site key used on the reader sign-up modal.</p>';
}

function ipob_accounts_field_secret_key() {
	$options    = get_option( 'ipob_accounts_settings', array() );
	$secret_key = $options['turnstile_secret_key'] ?? '';
	echo '<input type="password" name="ipob_accounts_settings[turnstile_secret_key]" value="' . esc_attr( $secret_key ) . '" class="regular-text" placeholder="0x4AAAAAA...">';
	echo '<p class="description">Secret key used for server-side verification with Cloudflare API.</p>';
}

/**
 * Render admin settings page.
 */
function ipob_accounts_render_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}

	$audit_log = get_option( 'ipob_accounts_audit_log', array() );
	?>
	<div class="wrap">
		<h1><?php echo esc_html__( 'IPOB Reader Accounts & Moderation Settings', 'ipob-accounts' ); ?></h1>
		
		<div style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px; padding:20px; margin-top:20px; max-width:850px;">
			<form method="post" action="options.php">
				<?php
				settings_fields( 'ipob_accounts_options_group' );
				do_settings_sections( 'ipob-accounts-settings' );
				submit_button( 'Save Security Keys' );
				?>
			</form>
		</div>

		<!-- ACTIVE SECURITY RULES SUMMARY -->
		<div style="background:#F8FAFC; border:1px solid #CBD5E1; border-radius:8px; padding:20px; margin-top:24px; max-width:850px;">
			<h3 style="margin-top:0;">🛡️ Active Security & Moderation Rules (Hardened by Design)</h3>
			<ul style="line-height:1.7; color:#334155; margin-left:18px; list-style-type:disc;">
				<li><strong>Passwordless OTP:</strong> 6-digit random code, SHA-256 hashed storage, valid 10 minutes, single use.</li>
				<li><strong>Lockout Policy:</strong> 5 failed attempts locks target email for 15 minutes.</li>
				<li><strong>Rate Limiting:</strong> Max 3 OTP emails/hr per email, max 3 OTP emails/hr per IP.</li>
				<li><strong>Comment Moderation:</strong> First comment held for editorial review. Banned words, URLs, phone numbers, and Telegram links held automatically.</li>
				<li><strong>Privacy (DPDP Act):</strong> Readers can self-delete their accounts via profile. Comments are scrubbed to "Former Reader".</li>
			</ul>
		</div>

		<!-- AUDIT LOG TABLE -->
		<div style="margin-top:32px; max-width:950px;">
			<h2>Recent Authentication & Security Audit Logs (Last 50 Events)</h2>
			<table class="widefat fixed striped">
				<thead>
					<tr>
						<th style="width:160px;">Timestamp</th>
						<th style="width:130px;">Action</th>
						<th style="width:100px;">Status</th>
						<th style="width:180px;">Masked User</th>
						<th>Details</th>
					</tr>
				</thead>
				<tbody>
					<?php if ( ! empty( $audit_log ) ) : ?>
						<?php foreach ( array_slice( $audit_log, 0, 50 ) as $entry ) : ?>
							<tr>
								<td><?php echo esc_html( $entry['timestamp'] ); ?></td>
								<td><code><?php echo esc_html( $entry['action'] ); ?></code></td>
								<td>
									<span class="badge" style="padding:2px 8px; border-radius:4px; font-weight:600; font-size:11px; background:<?php echo ( 'sent' === $entry['status'] || 'success' === $entry['status'] ) ? '#DEF7EC; color:#03543F;' : '#FDE8E8; color:#9B1C1C;'; ?>">
										<?php echo esc_html( strtoupper( $entry['status'] ) ); ?>
									</span>
								</td>
								<td><?php echo esc_html( $entry['masked_email'] ?? '—' ); ?></td>
								<td><?php echo esc_html( $entry['details'] ?? '' ); ?></td>
							</tr>
						<?php endforeach; ?>
					<?php else : ?>
						<tr>
							<td colspan="5" style="text-align:center; padding:16px;">No authentication events recorded yet.</td>
						</tr>
					<?php endif; ?>
				</tbody>
			</table>
		</div>
	</div>
	<?php
}
