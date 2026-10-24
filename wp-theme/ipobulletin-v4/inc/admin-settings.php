<?php
/**
 * IPO Bulletin — admin settings screen for API keys + a manual "refresh now" action.
 * Found under Settings > IPO Bulletin API in wp-admin.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

function ipob_register_settings_page() {
	add_options_page(
		__( 'IPO Bulletin API', 'ipo-bulletin' ),
		__( 'IPO Bulletin API', 'ipo-bulletin' ),
		'manage_options',
		'ipob-api-settings',
		'ipob_render_settings_page'
	);
}
add_action( 'admin_menu', 'ipob_register_settings_page' );

function ipob_render_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) return;

	if ( isset( $_POST['ipob_settings_nonce'] ) && wp_verify_nonce( $_POST['ipob_settings_nonce'], 'ipob_save_settings' ) ) {
		$settings = array(
			'ipoguru_api_key'           => isset( $_POST['ipoguru_api_key'] ) ? sanitize_text_field( wp_unslash( $_POST['ipoguru_api_key'] ) ) : '',
			'enable_community_gmp_feed' => isset( $_POST['enable_community_gmp_feed'] ) ? '1' : '0',
		);
		update_option( IPOB_Data::OPTION_KEY, $settings );
		IPOB_Data::clear_cache();
		if ( function_exists( 'ipob_refresh_all_live_data' ) ) ipob_refresh_all_live_data(); // re-warm now, so the next visitor doesn't hit a cold cache
		echo '<div class="notice notice-success"><p>' . esc_html__( 'Saved and refreshed — fresh data is loaded now, ready for the next visitor.', 'ipo-bulletin' ) . '</p></div>';
	}

	if ( isset( $_POST['ipob_refresh_nonce'] ) && wp_verify_nonce( $_POST['ipob_refresh_nonce'], 'ipob_refresh_cache' ) ) {
		IPOB_Data::clear_cache();
		if ( function_exists( 'ipob_refresh_all_live_data' ) ) ipob_refresh_all_live_data();
		echo '<div class="notice notice-success"><p>' . esc_html__( 'Refreshed — fresh data is loaded now, ready for the next visitor.', 'ipo-bulletin' ) . '</p></div>';
	}

	if ( isset( $_POST['ipob_clear_widgets_nonce'] ) && wp_verify_nonce( $_POST['ipob_clear_widgets_nonce'], 'ipob_clear_widgets' ) ) {
		$sidebars_widgets = wp_get_sidebars_widgets();
		foreach ( $sidebars_widgets as $sidebar_id => $widgets ) {
			if ( $sidebar_id === 'wp_inactive_widgets' ) continue;
			$sidebars_widgets[ $sidebar_id ] = array();
		}
		wp_set_sidebars_widgets( $sidebars_widgets );
		echo '<div class="notice notice-success"><p>' . esc_html__( 'Default WordPress widgets (Recent Comments, Archives, Categories etc.) have been cleared from the sidebar.', 'ipo-bulletin' ) . '</p></div>';
	}

	$settings = IPOB_Data::settings();
	?>
	<div class="wrap">
		<h1><?php esc_html_e( 'IPO Bulletin — API settings', 'ipo-bulletin' ); ?></h1>
		<p><?php esc_html_e( 'This connects your site to two free data sources: IPO Guru (for grey market premium and subscription figures) and ipoalerts.in (for the core IPO calendar — no key needed for that one).', 'ipo-bulletin' ); ?></p>

		<form method="post">
			<?php wp_nonce_field( 'ipob_save_settings', 'ipob_settings_nonce' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th scope="row"><label for="ipoguru_api_key"><?php esc_html_e( 'IPO Guru API key', 'ipo-bulletin' ); ?></label></th>
					<td>
						<input type="text" id="ipoguru_api_key" name="ipoguru_api_key" value="<?php echo esc_attr( $settings['ipoguru_api_key'] ); ?>" class="regular-text">
						<p class="description">
							<?php esc_html_e( 'Get a free key at ipoguru.in — free tier includes 300 requests/day, which is far more than this site needs since data is cached for 3 hours.', 'ipo-bulletin' ); ?>
						</p>
					</td>
				</tr>
				<tr>
					<th scope="row"><?php esc_html_e( 'Community GMP & Scrape Feeds', 'ipo-bulletin' ); ?></th>
					<td>
						<label>
							<input type="checkbox" name="enable_community_gmp_feed" value="1" <?php checked( ! empty( $settings['enable_community_gmp_feed'] ) ); ?>>
							<?php esc_html_e( 'Permit community-run fallback feeds to populate secondary data while no dedicated aggregator key is active', 'ipo-bulletin' ); ?>
						</label>
						<p class="description" style="margin-top:8px; line-height:1.5;">
							<strong><?php esc_html_e( 'Active Community-Run Sources (Baseline v3.9.1 Parity):', 'ipo-bulletin' ); ?></strong><br>
							&bull; <strong>krupashree1996/ipo-exchange-scrape</strong> — Community GitHub daily scraper for official NSE/BSE issues.<br>
							&bull; <strong>awesome-et/IPOFetch</strong> — Community GitHub repository scraping informal InvestorGain grey market estimates.<br>
							&bull; <strong>api.ipoalerts.in</strong> — Third-party community IPO alert API.<br>
							<em><?php esc_html_e( 'Grey market premiums are unofficial informal dealer quotes and are labeled as "Unofficial" across all public tables. These interim community feeds will be superseded by IPO Bulletin\'s proprietary in-house GMP aggregator.', 'ipo-bulletin' ); ?></em>
						</p>
					</td>
				</tr>
			</table>
			<?php submit_button( __( 'Save settings', 'ipo-bulletin' ) ); ?>
		</form>

		<hr>
		<h2><?php esc_html_e( 'Cache', 'ipo-bulletin' ); ?></h2>
		<p><?php esc_html_e( 'IPO data is cached for 3 hours so the site stays fast and stays within free API limits. Use this if you need the newest numbers right now.', 'ipo-bulletin' ); ?></p>
		<form method="post">
			<?php wp_nonce_field( 'ipob_refresh_cache', 'ipob_refresh_nonce' ); ?>
			<?php submit_button( __( 'Refresh data now', 'ipo-bulletin' ), 'secondary' ); ?>
		</form>

		<hr>
		<h2><?php esc_html_e( 'Sidebar clean-up', 'ipo-bulletin' ); ?></h2>
		<p><?php esc_html_e( 'If your sidebar is still showing default WordPress widgets like Recent Comments, Archives or Categories (common right after installing on a fresh WordPress site), click below to remove them. Your custom IPO Bulletin sidebar widgets are unaffected.', 'ipo-bulletin' ); ?></p>
		<form method="post">
			<?php wp_nonce_field( 'ipob_clear_widgets', 'ipob_clear_widgets_nonce' ); ?>
			<?php submit_button( __( 'Clear default widgets', 'ipo-bulletin' ), 'secondary' ); ?>
		</form>
	</div>
	<?php
}


// --- Theme 4.0 Style 2 Settings ---
add_action( 'customize_register', function( $wp_customize ) {
    $wp_customize->add_section( 'ipob_theme4_options', array(
        'title'    => __( 'Theme 4.0 Modern Fintech Options', 'ipobulletin' ),
        'priority' => 30,
    ) );

    // Comment System Choice: Option B (Helpful / Ask Question) vs Option A (Standard WP Comments)
    $wp_customize->add_setting( 'ipob_comment_system', array(
        'default'           => 'option_b',
        'sanitize_callback' => 'sanitize_text_field',
    ) );
    $wp_customize->add_control( 'ipob_comment_system', array(
        'label'       => __( 'Comment System Mode', 'ipobulletin' ),
        'description' => __( 'Choose between Option B (Instant "Was this helpful?" & Ask Question) or Option A (Standard Moderated Comments).', 'ipobulletin' ),
        'section'     => 'ipob_theme4_options',
        'type'        => 'select',
        'choices'     => array(
            'option_b' => __( 'Option B: Helpful Feedback + Ask a Question (Default)', 'ipobulletin' ),
            'option_a' => __( 'Option A: Standard Moderated Comments', 'ipobulletin' ),
            'both'     => __( 'Both: Helpful Feedback + Moderated Discussion', 'ipobulletin' ),
        ),
    ) );

    // Live Ticker Display (4.0.7: a NEW key; the rc15 key ipob_enable_live_ticker is ignored on purpose)
    $wp_customize->add_setting( 'ipob_ticker_visible', array(
        'default'           => true,
        'sanitize_callback' => 'wp_validate_boolean',
    ) );
    $wp_customize->add_control( 'ipob_ticker_visible', array(
        'label'       => __( 'Show the live market ticker', 'ipobulletin' ),
        'description' => __( 'On by default. The old "Enable Live Market Ticker" setting is ignored: it was stored per theme folder, which is why the strip vanished after an update.', 'ipobulletin' ),
        'section'     => 'ipob_theme4_options',
        'type'        => 'checkbox',
    ) );
} );
