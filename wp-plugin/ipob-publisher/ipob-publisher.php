<?php
/**
 * Plugin Name:       IPO Bulletin Publisher Controller
 * Plugin URI:        https://ipobulletin.com
 * Description:       Live publishing control dashboard and on-demand cloud dispatcher for IPO Bulletin. Monitors the 15-post daily schedule, tracks publishing window (07:00–23:00 IST), and triggers cloud article generation runs on GitHub Actions.
 * Version:           1.0.0
 * Requires at least: 6.0
 * Requires PHP:      7.4
 * Author:            Team IPO Bulletin
 * Author URI:        https://ipobulletin.com/about-us/
 * License:           GPL-2.0-or-later
 * Text Domain:       ipob-publisher
 */

defined( 'ABSPATH' ) || exit;

define( 'IPOB_PUBLISHER_VERSION', '1.0.0' );
define( 'IPOB_PUBLISHER_DIR', plugin_dir_path( __FILE__ ) );
define( 'IPOB_PUBLISHER_URL', plugin_dir_url( __FILE__ ) );

/**
 * Helper: Get current IST DateTime object
 */
function ipob_publisher_get_ist_time() {
    return new DateTime( 'now', new DateTimeZone( 'Asia/Kolkata' ) );
}

/**
 * Helper: Count posts published today (IST day: 00:00 to 23:59 IST)
 */
function ipob_publisher_get_today_count() {
    $now_ist = ipob_publisher_get_ist_time();
    $start_of_day_ist = $now_ist->format( 'Y-m-d 00:00:00' );
    
    // Convert to UTC for MySQL query
    $utc_tz = new DateTimeZone( 'UTC' );
    $dt_start = new DateTime( $start_of_day_ist, new DateTimeZone( 'Asia/Kolkata' ) );
    $dt_start->setTimezone( $utc_tz );
    $after_utc = $dt_start->format( 'Y-m-d H:i:s' );

    global $wpdb;
    $count = $wpdb->get_var( $wpdb->prepare(
        "SELECT COUNT(*) FROM {$wpdb->posts} 
         WHERE post_status = 'publish' 
           AND post_type = 'post' 
           AND post_date_gmt >= %s",
        $after_utc
    ) );

    return intval( $count );
}

/**
 * Helper: Get newest published post
 */
function ipob_publisher_get_latest_post() {
    $posts = get_posts( array(
        'numberposts' => 1,
        'post_status' => 'publish',
        'post_type'   => 'post',
        'orderby'     => 'date',
        'order'       => 'DESC',
    ) );

    if ( empty( $posts ) ) {
        return null;
    }

    $p = $posts[0];
    $dt = new DateTime( $p->post_date_gmt, new DateTimeZone( 'UTC' ) );
    $dt->setTimezone( new DateTimeZone( 'Asia/Kolkata' ) );

    return array(
        'id'       => $p->ID,
        'title'    => get_the_title( $p->ID ),
        'url'      => get_permalink( $p->ID ),
        'time_ist' => $dt->format( 'h:i A' ),
        'date_ist' => $dt->format( 'd M Y' ),
    );
}

/**
 * Dispatch GitHub Actions publish workflow
 */
function ipob_publisher_dispatch_github() {
    $token = defined( 'IPOB_GITHUB_TOKEN' ) ? IPOB_GITHUB_TOKEN : get_option( 'ipob_publisher_gh_token', '' );
    $repo  = get_option( 'ipob_publisher_gh_repo', 'tinyshark1/ipobulletin-automation' );
    $wf    = 'publish.yml';

    if ( empty( $token ) ) {
        return new WP_Error( 'missing_token', 'GitHub Personal Access Token is not configured. Please enter it in the plugin settings below.' );
    }

    $url = "https://api.github.com/repos/{$repo}/actions/workflows/{$wf}/dispatches";
    $response = wp_remote_post( $url, array(
        'headers' => array(
            'Authorization' => 'Bearer ' . trim( $token ),
            'Accept'        => 'application/vnd.github.v3+json',
            'User-Agent'    => 'IPOBulletin-PublisherController/1.0',
        ),
        'body'    => json_encode( array( 'ref' => 'main' ) ),
        'timeout' => 20,
    ) );

    if ( is_wp_error( $response ) ) {
        return $response;
    }

    $code = wp_remote_retrieve_response_code( $response );
    if ( $code === 204 || $code === 200 ) {
        return true;
    }

    $body = wp_remote_retrieve_body( $response );
    return new WP_Error( 'github_error', "GitHub API responded with HTTP {$code}: " . substr( $body, 0, 200 ) );
}

/**
 * Register Admin Menu
 */
add_action( 'admin_menu', function () {
    add_menu_page(
        'IPO Publisher',
        'IPO Publisher',
        'manage_options',
        'ipob-publisher',
        'ipob_publisher_render_admin_page',
        'dashicons-cloud-saved',
        26
    );
} );

/**
 * Register Settings
 */
add_action( 'admin_init', function () {
    register_setting( 'ipob_publisher_group', 'ipob_publisher_gh_token' );
    register_setting( 'ipob_publisher_group', 'ipob_publisher_gh_repo' );
    register_setting( 'ipob_publisher_group', 'ipob_publisher_daily_cap' );
} );

/**
 * Add Dashboard Widget
 */
add_action( 'wp_dashboard_setup', function () {
    wp_add_dashboard_widget(
        'ipob_publisher_dashboard_widget',
        '⚡ IPO Bulletin Publication Monitor',
        'ipob_publisher_render_dashboard_widget'
    );
} );

/**
 * Render Dashboard Widget
 */
function ipob_publisher_render_dashboard_widget() {
    $now_ist   = ipob_publisher_get_ist_time();
    $hour      = intval( $now_ist->format( 'G' ) );
    $in_window = ( $hour >= 7 && $hour <= 23 );
    $count     = ipob_publisher_get_today_count();
    $cap       = intval( get_option( 'ipob_publisher_daily_cap', 15 ) );
    $pct       = min( 100, round( ( $count / max( 1, $cap ) ) * 100 ) );
    $latest    = ipob_publisher_get_latest_post();

    ?>
    <div style="font-family: -apple-system, BlinkMacSystemFont, sans-serif;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
            <div>
                <span style="font-size: 24px; font-weight: 700; color: #0f172a;"><?php echo esc_html( $count ); ?></span>
                <span style="color: #64748b; font-size: 14px;"> / <?php echo esc_html( $cap ); ?> posts today</span>
            </div>
            <div>
                <?php if ( $in_window ) : ?>
                    <span style="background: #ecfdf5; color: #047857; font-weight: 600; font-size: 11px; padding: 4px 8px; border-radius: 9999px;">● Publishing Window Active</span>
                <?php else : ?>
                    <span style="background: #f1f5f9; color: #64748b; font-weight: 600; font-size: 11px; padding: 4px 8px; border-radius: 9999px;">🌙 Night Rest (07:00-23:00 IST)</span>
                <?php endif; ?>
            </div>
        </div>

        <div style="background: #e2e8f0; height: 8px; border-radius: 4px; overflow: hidden; margin-bottom: 12px;">
            <div style="background: <?php echo ( $count >= $cap ) ? '#10b981' : '#3b82f6'; ?>; width: <?php echo esc_attr( $pct ); ?>%; height: 100%;"></div>
        </div>

        <?php if ( $latest ) : ?>
            <p style="font-size: 12px; color: #334155; margin: 0 0 12px;">
                <strong>Latest:</strong> <a href="<?php echo esc_url( $latest['url'] ); ?>" target="_blank"><?php echo esc_html( $latest['title'] ); ?></a>
                <span style="color: #94a3b8; font-size: 11px;">(<?php echo esc_html( $latest['time_ist'] ); ?> IST)</span>
            </p>
        <?php endif; ?>

        <div style="display: flex; gap: 8px; align-items: center;">
            <a href="<?php echo esc_url( admin_url( 'admin.php?page=ipob-publisher' ) ); ?>" class="button button-primary">Open Publisher Controller</a>
        </div>
    </div>
    <?php
}

/**
 * Render Admin Controller Page
 */
function ipob_publisher_render_admin_page() {
    if ( ! current_user_can( 'manage_options' ) ) {
        return;
    }

    $message = '';
    $msg_type = 'info';

    // Handle Manual Trigger
    if ( isset( $_POST['ipob_trigger_publish'] ) && check_admin_referer( 'ipob_trigger_publish_action', 'ipob_trigger_nonce' ) ) {
        $result = ipob_publisher_dispatch_github();
        if ( is_wp_error( $result ) ) {
            $message  = 'Trigger Failed: ' . $result->get_error_message();
            $msg_type = 'error';
        } else {
            $message  = 'Success! Cloud publishing workflow has been triggered on GitHub Actions. Article will be generated and published in 2-3 minutes.';
            $msg_type = 'success';
        }
    }

    $now_ist   = ipob_publisher_get_ist_time();
    $hour      = intval( $now_ist->format( 'G' ) );
    $in_window = ( $hour >= 7 && $hour <= 23 );
    $count     = ipob_publisher_get_today_count();
    $cap       = intval( get_option( 'ipob_publisher_daily_cap', 15 ) );
    $pct       = min( 100, round( ( $count / max( 1, $cap ) ) * 100 ) );
    $latest    = ipob_publisher_get_latest_post();
    $repo      = get_option( 'ipob_publisher_gh_repo', 'tinyshark1/ipobulletin-automation' );
    $token     = get_option( 'ipob_publisher_gh_token', '' );

    ?>
    <div class="wrap" style="max-width: 900px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <h1 style="display: flex; align-items: center; gap: 10px;">
            <span class="dashicons dashicons-cloud-saved" style="font-size: 32px; width: 32px; height: 32px; color: #2563eb;"></span>
            IPO Bulletin Publisher Controller
        </h1>
        <p style="color: #64748b; font-size: 14px; margin-top: 4px;">
            Controls and monitors the autonomous 15-post publishing engine across GitHub Actions, Vertex AI, and WordPress.
        </p>

        <?php if ( ! empty( $message ) ) : ?>
            <div class="notice notice-<?php echo esc_attr( $msg_type ); ?> is-dismissible" style="margin: 15px 0;">
                <p><strong><?php echo esc_html( $message ); ?></strong></p>
            </div>
        <?php endif; ?>

        <!-- METRICS CARDS -->
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin: 20px 0;">
            <!-- CARD 1: TODAY'S POSTS -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748b; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Today's Output</div>
                <div style="font-size: 32px; font-weight: 700; color: #0f172a; margin: 8px 0 4px;">
                    <?php echo esc_html( $count ); ?> <span style="font-size: 16px; color: #94a3b8; font-weight: 400;">/ <?php echo esc_html( $cap ); ?></span>
                </div>
                <div style="background: #f1f5f9; height: 8px; border-radius: 4px; overflow: hidden; margin-top: 10px;">
                    <div style="background: <?php echo ( $count >= $cap ) ? '#10b981' : '#3b82f6'; ?>; width: <?php echo esc_attr( $pct ); ?>%; height: 100%;"></div>
                </div>
                <div style="color: #64748b; font-size: 12px; margin-top: 8px;">
                    <?php echo esc_html( $pct ); ?>% of daily target reached
                </div>
            </div>

            <!-- CARD 2: PUBLISHING WINDOW -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748b; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Window Status</div>
                <div style="margin: 12px 0;">
                    <?php if ( $in_window ) : ?>
                        <span style="background: #ecfdf5; color: #047857; font-weight: 700; font-size: 14px; padding: 6px 12px; border-radius: 9999px; border: 1px solid #a7f3d0;">
                            ● ACTIVE (07:00 – 23:00 IST)
                        </span>
                    <?php else : ?>
                        <span style="background: #f8fafc; color: #64748b; font-weight: 700; font-size: 14px; padding: 6px 12px; border-radius: 9999px; border: 1px solid #e2e8f0;">
                            🌙 RESTING (Resumes at 07:00 IST)
                        </span>
                    <?php endif; ?>
                </div>
                <div style="color: #64748b; font-size: 12px; margin-top: 14px;">
                    Current Time: <strong><?php echo esc_html( $now_ist->format( 'h:i A' ) ); ?> IST</strong>
                </div>
            </div>

            <!-- CARD 3: SCHEDULE CADENCE -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748b; font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Cloud Schedule</div>
                <div style="font-size: 20px; font-weight: 700; color: #0f172a; margin: 8px 0 4px;">
                    Hourly at :07 UTC
                </div>
                <p style="color: #64748b; font-size: 12px; margin: 4px 0 0;">
                    Automatic catch-up enabled (up to 2 posts/run when behind pace). Cooldown: 25 mins.
                </p>
            </div>
        </div>

        <!-- ACTION BOX: PUBLISH NOW -->
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 24px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
            <h2 style="margin-top: 0; font-size: 18px; color: #0f172a;">⚡ On-Demand Publishing Dispatch</h2>
            <p style="color: #475569; font-size: 13px;">
                Trigger an immediate cloud generation run right now. GitHub Actions will pick the top verified trending financial topic, generate the article via Vertex AI, produce a scene image, and publish it live to WordPress.
            </p>
            <form method="post" action="" style="margin-top: 16px;">
                <?php wp_nonce_field( 'ipob_trigger_publish_action', 'ipob_trigger_nonce' ); ?>
                <button type="submit" name="ipob_trigger_publish" class="button button-primary button-hero" style="font-weight: 600; display: inline-flex; align-items: center; gap: 8px;">
                    <span class="dashicons dashicons-update"></span>
                    Trigger Publish Run Now
                </button>
                <a href="https://github.com/<?php echo esc_attr( $repo ); ?>/actions/workflows/publish.yml" target="_blank" class="button button-secondary" style="margin-left: 12px; padding: 0 14px; height: 46px; line-height: 44px;">
                    View Live GitHub Actions Runs ↗
                </a>
            </form>
        </div>

        <!-- LATEST POSTS LIST -->
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 24px; margin-bottom: 24px;">
            <h2 style="margin-top: 0; font-size: 18px; color: #0f172a;">Recent Publications Today</h2>
            <?php
            $recent = get_posts( array(
                'numberposts' => 5,
                'post_status' => 'publish',
                'post_type'   => 'post',
                'orderby'     => 'date',
                'order'       => 'DESC',
            ) );
            ?>
            <?php if ( ! empty( $recent ) ) : ?>
                <table class="wp-list-table widefat fixed striped">
                    <thead>
                        <tr>
                            <th style="width: 80px;">ID</th>
                            <th>Headline</th>
                            <th style="width: 140px;">Published (IST)</th>
                            <th style="width: 100px;">Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php foreach ( $recent as $r ) : ?>
                            <?php
                            $dt = new DateTime( $r->post_date_gmt, new DateTimeZone( 'UTC' ) );
                            $dt->setTimezone( new DateTimeZone( 'Asia/Kolkata' ) );
                            ?>
                            <tr>
                                <td>#<?php echo esc_html( $r->ID ); ?></td>
                                <td><strong><a href="<?php echo esc_url( get_permalink( $r->ID ) ); ?>" target="_blank"><?php echo esc_html( get_the_title( $r->ID ) ); ?></a></strong></td>
                                <td><?php echo esc_html( $dt->format( 'd M, h:i A' ) ); ?></td>
                                <td><a href="<?php echo esc_url( get_edit_post_link( $r->ID ) ); ?>" class="button button-small">Edit</a></td>
                            </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>
            <?php else : ?>
                <p style="color: #64748b;">No posts published yet today.</p>
            <?php endif; ?>
        </div>

        <!-- CONFIGURATION SETTINGS -->
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 24px;">
            <h2 style="margin-top: 0; font-size: 18px; color: #0f172a;">GitHub Dispatch Credentials</h2>
            <p style="color: #64748b; font-size: 13px;">
                Required only to enable the "Trigger Publish Run Now" button above. Stored securely in your WordPress database.
            </p>
            <form method="post" action="options.php">
                <?php settings_fields( 'ipob_publisher_group' ); ?>
                <table class="form-table">
                    <tr>
                        <th scope="row"><label for="ipob_publisher_gh_repo">GitHub Repository</label></th>
                        <td>
                            <input name="ipob_publisher_gh_repo" type="text" id="ipob_publisher_gh_repo" value="<?php echo esc_attr( $repo ); ?>" class="regular-text" />
                            <p class="description">Format: username/repo-name (e.g. tinyshark1/ipobulletin-automation)</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_gh_token">GitHub Personal Access Token (PAT)</label></th>
                        <td>
                            <input name="ipob_publisher_gh_token" type="password" id="ipob_publisher_gh_token" value="<?php echo esc_attr( $token ); ?>" class="regular-text" autocomplete="off" />
                            <p class="description">Requires <code>repo</code> or <code>workflow</code> permissions to dispatch the publishing workflow.</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_daily_cap">Daily Target Posts</label></th>
                        <td>
                            <input name="ipob_publisher_daily_cap" type="number" id="ipob_publisher_daily_cap" value="<?php echo esc_attr( $cap ); ?>" class="small-text" min="1" max="50" />
                            <p class="description">Target post quota per IST calendar day (Default: 15).</p>
                        </td>
                    </tr>
                </table>
                <?php submit_button( 'Save Credentials' ); ?>
            </form>
        </div>
    </div>
    <?php
}

/**
 * REST API Endpoints for Headless Monitoring & Dispatch
 */
add_action( 'rest_api_init', function () {
    register_rest_route( 'ipob-publisher/v1', '/status', array(
        'methods'             => 'GET',
        'callback'            => function () {
            $now_ist   = ipob_publisher_get_ist_time();
            $hour      = intval( $now_ist->format( 'G' ) );
            $count     = ipob_publisher_get_today_count();
            $cap       = intval( get_option( 'ipob_publisher_daily_cap', 15 ) );
            $latest    = ipob_publisher_get_latest_post();

            return rest_ensure_response( array(
                'success'      => true,
                'today_count'  => $count,
                'target'       => $cap,
                'in_window'    => ( $hour >= 7 && $hour <= 23 ),
                'ist_time'     => $now_ist->format( 'Y-m-d H:i:s' ),
                'latest_post'  => $latest,
            ) );
        },
        'permission_callback' => '__return_true',
    ) );
} );
