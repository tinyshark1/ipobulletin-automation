<?php
/**
 * Plugin Name:       IPO Bulletin Publisher Controller & Mobile App
 * Plugin URI:        https://ipobulletin.com
 * Description:       Live publishing control dashboard, mobile iOS web app, and autonomous fallback watchdog for IPO Bulletin. Monitors the 10-post daily schedule, governs hourly pacing (07:00–23:00 IST), auto-recovers missed or delayed GitHub Actions slots, and triggers cloud article generation on-demand.
 * Version:           1.4.3
 * Requires at least: 6.0
 * Requires PHP:      7.4
 * Author:            Team IPO Bulletin
 * Author URI:        https://ipobulletin.com/about-us/
 * License:           GPL-2.0-or-later
 * Text Domain:       ipob-publisher
 */

defined( 'ABSPATH' ) || exit;

define( 'IPOB_PUBLISHER_VERSION', '1.4.3' );

/*
 * Security (1.3.0, work order D):
 *  - The secret key never travels in a URL. The phone page (/?ipob_app=1) needs a logged-in administrator
 *    (WordPress login cookie) and calls the REST API with a WordPress nonce.
 *  - POST /trigger accepts the secret key only in the "Authorization: Bearer <key>" header (iOS Shortcuts),
 *    or a logged-in administrator; never GET, never ?key= or a body field.
 *  - /status and /watchdog need manage_options.
 *  - Every dispatch runs governed (force=false): a topic from the phone cannot bypass the publishing rules.
 *  - GitHub token: use a fine-grained personal access token for this repository only, permission
 *    "Actions: Read and write", expiring in 90 days or less (see README.md).
 */
define( 'IPOB_PUBLISHER_DIR', plugin_dir_path( __FILE__ ) );
define( 'IPOB_PUBLISHER_URL', plugin_dir_url( __FILE__ ) );

// 1.4.0: publishing guarantee layer L2 (slot lock, outcomes, observer, evergreen fallback publisher)
require_once IPOB_PUBLISHER_DIR . 'includes/guarantee.php';

/**
 * Helper: Get or initialize Secret API Key for mobile / webhook access
 */
function ipob_publisher_get_api_key() {
    $key = get_option( 'ipob_publisher_api_key', '' );
    if ( empty( $key ) ) {
        $key = wp_generate_password( 32, false );
        update_option( 'ipob_publisher_api_key', $key );
    }
    return $key;
}

/**
 * Helper: Validate API Key or Admin user
 */
function ipob_publisher_is_authorized( $provided_key = '' ) {
    if ( current_user_can( 'manage_options' ) ) {
        return true;
    }
    $valid_key = ipob_publisher_get_api_key();
    if ( ! empty( $provided_key ) && hash_equals( $valid_key, trim( $provided_key ) ) ) {
        return true;
    }
    return false;
}

/** Secret key from the Authorization: Bearer header only ('' when absent). */
function ipob_publisher_header_key( WP_REST_Request $request ) {
    $auth = (string) $request->get_header( 'Authorization' );
    return preg_match( '/^Bearer\s+(\S+)$/i', trim( $auth ), $m ) ? $m[1] : '';
}

function ipob_publisher_admin_only() {
    return current_user_can( 'manage_options' );
}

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
function ipob_publisher_dispatch_github( $custom_topic = '', $force = false, $extra_inputs = array() ) {
    $force = false;   // 1.3.0: never bypass the publishing rules (pacing, same-company, listed-company gates)
    $token = defined( 'IPOB_GITHUB_TOKEN' ) ? IPOB_GITHUB_TOKEN : get_option( 'ipob_publisher_gh_token', '' );
    $repo  = get_option( 'ipob_publisher_gh_repo', 'tinyshark1/ipobulletin-automation' );
    $wf    = 'publish.yml';

    if ( empty( $token ) ) {
        return new WP_Error( 'missing_token', 'GitHub Personal Access Token is not configured. Please enter it in the plugin settings.' );
    }

    $url = "https://api.github.com/repos/{$repo}/actions/workflows/{$wf}/dispatches";
    $inputs = array(
        'force' => $force ? 'true' : 'false',
        'topic' => sanitize_text_field( $custom_topic ),
    );
    // 1.4.0: recovery / model / source (publish.yml inputs); only these keys, only plain values.
    foreach ( array( 'recovery', 'model', 'source' ) as $k ) {
        if ( isset( $extra_inputs[ $k ] ) ) {
            $inputs[ $k ] = sanitize_key( $extra_inputs[ $k ] );
        }
    }
    $send = function ( $inputs ) use ( $url, $token ) {
        return wp_remote_post( $url, array(
            'headers' => array(
                'Authorization' => 'Bearer ' . trim( $token ),
                'Accept'        => 'application/vnd.github.v3+json',
                'User-Agent'    => 'IPOBulletin-PublisherController/1.4',
                'Content-Type'  => 'application/json',
            ),
            'body'    => wp_json_encode( array( 'ref' => 'main', 'inputs' => $inputs ) ),
            'timeout' => 20,
        ) );
    };
    $response = $send( $inputs );
    // An older publish.yml without the 1.4.0 inputs answers 422: send the original two inputs instead.
    if ( ! is_wp_error( $response ) && 422 === (int) wp_remote_retrieve_response_code( $response ) && count( $inputs ) > 2 ) {
        $response = $send( array( 'force' => $inputs['force'], 'topic' => $inputs['topic'] ) );
    }

    if ( is_wp_error( $response ) ) {
        return $response;
    }

    $code = wp_remote_retrieve_response_code( $response );
    if ( $code === 204 || $code === 200 ) {
        return true;
    }

    $body = wp_remote_retrieve_body( $response );
    return new WP_Error( 'github_error', "GitHub API responded with HTTP {$code}: " . substr( $body, 0, 250 ) );
}

/**
 * Register 30-minute cron schedule for autonomous fallback watchdog
 */
add_filter( 'cron_schedules', function ( $schedules ) {
    if ( ! isset( $schedules['ipob_every_30_minutes'] ) ) {
        $schedules['ipob_every_30_minutes'] = array(
            'interval' => 1800,
            'display'  => __( 'Every 30 Minutes (IPO Watchdog)', 'ipob-publisher' ),
        );
    }
    return $schedules;
} );

/**
 * Schedule watchdog cron if not already scheduled
 */
add_action( 'init', function () {
    if ( ! wp_next_scheduled( 'ipob_publisher_watchdog_cron' ) ) {
        wp_schedule_event( time(), 'ipob_every_30_minutes', 'ipob_publisher_watchdog_cron' );
    }
} );

/**
 * Autonomous Watchdog Worker
 * Monitors publishing pacing. If GitHub Actions drops or delays a scheduled run > 65 min during 07:00-23:00 IST,
 * WordPress autonomously dispatches the GitHub Actions pipeline with force=false so it respects the hourly governor.
 */
add_action( 'ipob_publisher_watchdog_cron', 'ipob_publisher_run_watchdog' );

function ipob_publisher_run_watchdog() {
    if ( ipob_publisher_observer_enabled() ) {
        // 1.4.0: the 5-minute observer (includes/guarantee.php) replaces the 65-minute watchdog.
        $r = ipob_publisher_observe();
        update_option( 'ipob_publisher_last_watchdog_status', 'Observer: ' . $r['action'] . ' - ' . $r['detail'] );
        update_option( 'ipob_publisher_last_watchdog_run', ipob_publisher_get_ist_time()->format( 'Y-m-d h:i A' ) );
        return;
    }
    $enabled = get_option( 'ipob_publisher_watchdog_enabled', '1' );
    if ( $enabled !== '1' && $enabled !== true && $enabled !== 'yes' && $enabled !== 1 ) {
        return;
    }

    $now_ist   = ipob_publisher_get_ist_time();
    $hour      = intval( $now_ist->format( 'G' ) );
    $in_window = ( $hour >= 7 && $hour <= 23 );
    if ( ! $in_window ) {
        update_option( 'ipob_publisher_last_watchdog_status', sprintf( 'Idle (Night Rest): Current IST %s is outside 07:00–23:00 window', $now_ist->format( 'h:i A' ) ) );
        return;
    }

    $cap = intval( get_option( 'ipob_publisher_daily_cap', 21 ) );
    $today_count = ipob_publisher_get_today_count();
    if ( $today_count >= $cap ) {
        update_option( 'ipob_publisher_last_watchdog_status', sprintf( 'Cap Met: %d/%d posts completed today', $today_count, $cap ) );
        return;
    }

    // Hourly pacing governor check:
    // Window starts at 07:00 IST. Hour 7 allows 1 post, Hour 8 allows 2 posts, etc.
    $max_allowed_by_hour = min( $cap, max( 0, $hour - 7 ) + 1 );
    if ( $today_count >= $max_allowed_by_hour ) {
        update_option( 'ipob_publisher_last_watchdog_status', sprintf( 'On Pace: %d/%d posts completed by hour %02d:00 IST (hourly limit: %d)', $today_count, $cap, $hour, $max_allowed_by_hour ) );
        return;
    }

    // Check time elapsed since newest post
    $latest = ipob_publisher_get_latest_post();
    $gap_mins = 999;
    if ( $latest && ! empty( $latest['id'] ) ) {
        $p = get_post( $latest['id'] );
        if ( $p ) {
            $post_time = strtotime( $p->post_date_gmt . ' UTC' );
            $gap_mins  = round( ( time() - $post_time ) / 60 );
        }
    }

    $threshold = intval( get_option( 'ipob_publisher_watchdog_gap', 65 ) );
    if ( $gap_mins < $threshold ) {
        update_option( 'ipob_publisher_last_watchdog_status', sprintf( 'Healthy: Latest post was %d mins ago (< threshold %d mins)', $gap_mins, $threshold ) );
        return;
    }

    // GitHub dropped or delayed scheduled run!
    // Trigger dispatch with force=false so publisher runs under governed pacing rules
    $res = ipob_publisher_dispatch_github( '', false, array( 'source' => 'wp-watchdog' ) );   // 1.3.1: no topic
    $status_msg = is_wp_error( $res ) 
        ? 'Watchdog Trigger Error: ' . $res->get_error_message()
        : sprintf( 'Watchdog Triggered: No post in %d mins (%d/%d posts, allowed %d). Dispatched GitHub Actions.', $gap_mins, $today_count, $cap, $max_allowed_by_hour );

    update_option( 'ipob_publisher_last_watchdog_status', $status_msg );
    update_option( 'ipob_publisher_last_watchdog_run', $now_ist->format( 'Y-m-d h:i A' ) );
}

/**
 * Intercept Mobile App URL: https://ipobulletin.com/?ipob_app=1
 */
add_action( 'template_redirect', function () {
    if ( ! isset( $_GET['ipob_app'] ) ) {
        return;
    }

    // 1.3.0: logged-in administrators only (WordPress login cookie); a ?key= in the URL is ignored.
    if ( ! current_user_can( 'manage_options' ) ) {
        wp_safe_redirect( wp_login_url( home_url( '/?ipob_app=1' ) ) );
        exit;
    }
    nocache_headers();
    ipob_publisher_render_mobile_app( true, '' );
    exit;
} );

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
    register_setting( 'ipob_publisher_group', 'ipob_publisher_api_key' );
    register_setting( 'ipob_publisher_group', 'ipob_publisher_watchdog_enabled' );
    register_setting( 'ipob_publisher_group', 'ipob_publisher_watchdog_gap' );
    register_setting( 'ipob_publisher_group', 'ipob_publisher_observer_enabled' );
    register_setting( 'ipob_publisher_group', 'ipob_publisher_alert_email', array( 'sanitize_callback' => 'sanitize_email' ) );
    // The Gemini key is write-only in the form: an empty field keeps the saved key.
    register_setting( 'ipob_publisher_group', 'ipob_publisher_gemini_key', array(
        'sanitize_callback' => function ( $v ) {
            $v = trim( (string) $v );
            return '' === $v ? (string) get_option( 'ipob_publisher_gemini_key', '' ) : sanitize_text_field( $v );
        },
    ) );
} );

/**
 * Register Dashboard Widget
 */
add_action( 'wp_dashboard_setup', function () {
    wp_add_dashboard_widget(
        'ipob_publisher_widget',
        'IPO Bulletin Publisher Status',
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
    $cap       = intval( get_option( 'ipob_publisher_daily_cap', 21 ) );
    $pct       = min( 100, round( ( $count / max( 1, $cap ) ) * 100 ) );
    $latest    = ipob_publisher_get_latest_post();

    ?>
    <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
            <div>
                <span style="font-size: 24px; font-weight: 700; color: #0f172a;"><?php echo esc_html( $count ); ?></span>
                <span style="color: #64748b; font-size: 14px;"> / <?php echo esc_html( $cap ); ?> posts today</span>
            </div>
            <div>
                <?php if ( $in_window ) : ?>
                    <span style="background: #ecfdf5; color: #047857; font-weight: 600; font-size: 11px; padding: 4px 8px; border-radius: 9999px;">● Window Active</span>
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
        $custom_topic = isset( $_POST['ipob_custom_topic'] ) ? sanitize_text_field( wp_unslash( $_POST['ipob_custom_topic'] ) ) : '';
        $result = ipob_publisher_dispatch_github( $custom_topic, false, array( 'source' => 'wp-admin' ) );
        if ( is_wp_error( $result ) ) {
            $message  = 'Trigger Failed: ' . $result->get_error_message();
            $msg_type = 'error';
        } else {
            $message  = 'Success! Cloud publishing workflow has been triggered on GitHub Actions. Article will be generated by Vertex AI & published in 2-3 minutes.';
            $msg_type = 'success';
        }
    }

    // Handle Manual Watchdog Run
    if ( isset( $_POST['ipob_run_watchdog'] ) && check_admin_referer( 'ipob_watchdog_action', 'ipob_watchdog_nonce' ) ) {
        ipob_publisher_run_watchdog();
        $message  = 'Watchdog status: ' . get_option( 'ipob_publisher_last_watchdog_status', 'Check completed.' );
        $msg_type = 'info';
    }

    $now_ist   = ipob_publisher_get_ist_time();
    $hour      = intval( $now_ist->format( 'G' ) );
    $in_window = ( $hour >= 7 && $hour <= 23 );
    $count     = ipob_publisher_get_today_count();
    $cap       = intval( get_option( 'ipob_publisher_daily_cap', 21 ) );
    $pct       = min( 100, round( ( $count / max( 1, $cap ) ) * 100 ) );
    $latest    = ipob_publisher_get_latest_post();
    $repo      = get_option( 'ipob_publisher_gh_repo', 'tinyshark1/ipobulletin-automation' );
    $token     = get_option( 'ipob_publisher_gh_token', '' );
    $api_key   = ipob_publisher_get_api_key();

    $watchdog_enabled = get_option( 'ipob_publisher_watchdog_enabled', '1' );
    $watchdog_gap     = intval( get_option( 'ipob_publisher_watchdog_gap', 65 ) );
    $watchdog_status  = get_option( 'ipob_publisher_last_watchdog_status', 'Active — monitoring 30-min heartbeat' );
    $watchdog_run     = get_option( 'ipob_publisher_last_watchdog_run', '' );

    $mobile_url = home_url( '/?ipob_app=1' );   // no key in the URL (1.3.0): log in to WordPress on the phone
    $qr_code_url = 'https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=' . rawurlencode( $mobile_url );

    ?>
    <div class="wrap" style="max-width: 960px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <h1 style="display: flex; align-items: center; gap: 10px;">
            <span class="dashicons dashicons-cloud-saved" style="font-size: 32px; width: 32px; height: 32px; color: #2563eb;"></span>
            IPO Bulletin Publisher Controller
        </h1>
        <p style="color: #64748b; font-size: 14px; margin-top: 4px;">
            Controls and monitors the autonomous 10-post publishing engine across GitHub Actions, Vertex AI, and WordPress.
        </p>

        <?php if ( ! empty( $message ) ) : ?>
            <div class="notice notice-<?php echo esc_attr( $msg_type ); ?> is-dismissible" style="margin: 15px 0;">
                <p><strong><?php echo esc_html( $message ); ?></strong></p>
            </div>
        <?php endif; ?>

        <?php ipob_publisher_render_layers_table(); ?>

        <!-- METRICS CARDS -->
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; margin: 20px 0;">
            <!-- CARD 1: TODAY'S POSTS -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="font-size: 12px; font-weight: 600; text-transform: uppercase; color: #64748b; letter-spacing: 0.5px;">Today's Output (IST)</div>
                <div style="margin: 10px 0; display: flex; align-items: baseline; gap: 8px;">
                    <span style="font-size: 36px; font-weight: 800; color: #0f172a; line-height: 1;"><?php echo esc_html( $count ); ?></span>
                    <span style="font-size: 16px; color: #64748b;">/ <?php echo esc_html( $cap ); ?> posts</span>
                </div>
                <div style="background: #e2e8f0; height: 8px; border-radius: 4px; overflow: hidden; margin-top: 8px;">
                    <div style="background: <?php echo ( $count >= $cap ) ? '#10b981' : '#3b82f6'; ?>; width: <?php echo esc_attr( $pct ); ?>%; height: 100%;"></div>
                </div>
                <div style="font-size: 11px; color: #94a3b8; margin-top: 6px;"><?php echo esc_html( $pct ); ?>% of daily quota completed</div>
            </div>

            <!-- CARD 2: SCHEDULE WINDOW -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="font-size: 12px; font-weight: 600; text-transform: uppercase; color: #64748b; letter-spacing: 0.5px;">Publishing Window</div>
                <div style="margin: 12px 0;">
                    <?php if ( $in_window ) : ?>
                        <span style="background: #ecfdf5; color: #047857; font-weight: 700; font-size: 14px; padding: 6px 12px; border-radius: 9999px; display: inline-flex; align-items: center; gap: 6px;">
                            <span style="display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10b981;"></span> ACTIVE (07:00 – 23:00 IST)
                        </span>
                    <?php else : ?>
                        <span style="background: #f1f5f9; color: #64748b; font-weight: 700; font-size: 14px; padding: 6px 12px; border-radius: 9999px; display: inline-flex; align-items: center; gap: 6px;">
                            🌙 NIGHT REST (Resumes 07:00 IST)
                        </span>
                    <?php endif; ?>
                </div>
                <div style="font-size: 12px; color: #64748b; margin-top: 8px;">Current IST Time: <strong><?php echo esc_html( $now_ist->format( 'h:i A' ) ); ?></strong></div>
            </div>

            <!-- CARD 3: LATEST ARTICLE -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="font-size: 12px; font-weight: 600; text-transform: uppercase; color: #64748b; letter-spacing: 0.5px;">Latest Publication</div>
                <?php if ( $latest ) : ?>
                    <div style="margin: 8px 0 4px; font-size: 13px; font-weight: 600; line-height: 1.4;">
                        <a href="<?php echo esc_url( $latest['url'] ); ?>" target="_blank" style="color: #2563eb; text-decoration: none;">
                            <?php echo esc_html( wp_trim_words( $latest['title'], 8 ) ); ?>
                        </a>
                    </div>
                    <div style="font-size: 11px; color: #94a3b8;">
                        Published at <?php echo esc_html( $latest['time_ist'] ); ?> IST today
                    </div>
                <?php else : ?>
                    <div style="margin: 10px 0; color: #94a3b8; font-size: 13px;">No posts published today yet.</div>
                <?php endif; ?>
            </div>

            <!-- CARD 4: FALLBACK WATCHDOG -->
            <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="font-size: 12px; font-weight: 600; text-transform: uppercase; color: #64748b; letter-spacing: 0.5px;">Fallback Watchdog</div>
                <div style="margin: 10px 0;">
                    <?php if ( $watchdog_enabled === '1' || $watchdog_enabled === true || $watchdog_enabled === 'yes' || $watchdog_enabled === 1 ) : ?>
                        <span style="background: #ecfdf5; color: #047857; font-weight: 700; font-size: 13px; padding: 5px 10px; border-radius: 9999px; display: inline-flex; align-items: center; gap: 5px;">
                            <span style="width: 8px; height: 8px; border-radius: 50%; background: #10b981;"></span> ACTIVE
                        </span>
                    <?php else : ?>
                        <span style="background: #fef2f2; color: #b91c1c; font-weight: 700; font-size: 13px; padding: 5px 10px; border-radius: 9999px;">
                            PAUSED
                        </span>
                    <?php endif; ?>
                </div>
                <div style="font-size: 12px; color: #475569; margin-top: 4px; line-height: 1.4;">
                    <strong>Status:</strong> <?php echo esc_html( $watchdog_status ); ?>
                </div>
                <?php if ( $watchdog_run ) : ?>
                    <div style="font-size: 11px; color: #94a3b8; margin-top: 4px;">Last Trigger: <?php echo esc_html( $watchdog_run ); ?></div>
                <?php endif; ?>
                <form method="post" style="margin-top: 10px;">
                    <?php wp_nonce_field( 'ipob_watchdog_action', 'ipob_watchdog_nonce' ); ?>
                    <button type="submit" name="ipob_run_watchdog" class="button button-secondary button-small" style="font-size: 11px;">Run Watchdog Check Now</button>
                </form>
            </div>
        </div>

        <!-- ON-DEMAND DISPATCH CONTROLLER -->
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 24px; margin-bottom: 24px;">
            <h2 style="margin-top: 0; font-size: 18px; color: #0f172a;">Trigger Cloud Article Generation</h2>
            <p style="color: #64748b; font-size: 13px;">
                Manually start a publish run immediately on GitHub Actions. It bypasses cooldown timers and initiates research, Vertex AI writing, scene image generation, and WordPress publication.
            </p>

            <form method="post" action="">
                <?php wp_nonce_field( 'ipob_trigger_publish_action', 'ipob_trigger_nonce' ); ?>
                
                <div style="margin-bottom: 16px;">
                    <label for="ipob_custom_topic" style="display: block; font-weight: 600; font-size: 13px; margin-bottom: 6px; color: #334155;">
                        Custom Topic or IPO Focus (Optional)
                    </label>
                    <input type="text" id="ipob_custom_topic" name="ipob_custom_topic" placeholder="e.g. Tata Capital IPO allotment or leave blank for auto-breaking news" style="width: 100%; max-width: 500px; padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 6px;" />
                    <p style="font-size: 11px; color: #94a3b8; margin: 4px 0 0;">Leave empty to let the engine auto-discover the highest-priority trending IPO from Google Trends and BSE/NSE wire.</p>
                </div>

                <div style="display: flex; gap: 12px; align-items: center;">
                    <button type="submit" name="ipob_trigger_publish" value="1" class="button button-primary button-hero" style="background: #2563eb; border-color: #1d4ed8; font-weight: 600; height: 42px; line-height: 40px; padding: 0 20px;">
                        🚀 Trigger Publish Run Now
                    </button>
                    <?php if ( empty( $token ) ) : ?>
                        <span style="color: #ef4444; font-size: 12px;">⚠️ Requires GitHub PAT configured below.</span>
                    <?php endif; ?>
                </div>
            </form>
        </div>

        <!-- MOBILE & IPHONE ACCESS CARD -->
        <div style="background: linear-gradient(135deg, #0f172a, #1e293b); color: #ffffff; border-radius: 12px; padding: 24px; margin-bottom: 24px; box-shadow: 0 4px 12px rgba(15,23,42,0.15);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 20px;">
                <div style="max-width: 580px;">
                    <div style="display: inline-block; background: #3b82f6; color: #fff; font-size: 11px; font-weight: 700; text-transform: uppercase; padding: 3px 8px; border-radius: 4px; margin-bottom: 8px;">
                        📱 Mobile App & Remote Access
                    </div>
                    <h2 style="color: #ffffff; margin: 0 0 10px; font-size: 20px;">Publish from Your iPhone Anytime, Anywhere</h2>
                    <p style="color: #94a3b8; font-size: 13px; line-height: 1.5; margin-bottom: 16px;">
                        You don't need to log into WordPress on your phone! Open this standalone mobile app link in Safari on your iPhone, tap <strong>Share</strong> ⎋ and choose <strong>"Add to Home Screen"</strong>. It installs as an app on your phone with a 1-tap publish button!
                    </p>

                    <div style="background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15); border-radius: 8px; padding: 12px; margin-bottom: 14px;">
                        <div style="font-size: 11px; color: #94a3b8; text-transform: uppercase; margin-bottom: 4px; font-weight: 600;">Your Private Mobile App URL:</div>
                        <input type="text" readonly value="<?php echo esc_url( $mobile_url ); ?>" style="width: 100%; background: transparent; color: #38bdf8; border: none; font-family: monospace; font-size: 12px;" onclick="this.select();" />
                    </div>

                    <div style="display: flex; gap: 10px; flex-wrap: wrap;">
                        <a href="<?php echo esc_url( $mobile_url ); ?>" target="_blank" class="button" style="background: #38bdf8; color: #0f172a; font-weight: 700; border: none; padding: 6px 16px; border-radius: 6px; text-decoration: none;">
                            Open Mobile App Preview ↗
                        </a>
                    </div>
                </div>

                <div style="text-align: center; background: #ffffff; padding: 12px; border-radius: 8px; display: inline-block;">
                    <img src="<?php echo esc_url( $qr_code_url ); ?>" alt="Scan with iPhone" width="160" height="160" style="display: block; border-radius: 4px;" />
                    <span style="display: block; color: #0f172a; font-size: 11px; font-weight: 600; margin-top: 6px;">📷 Scan with iPhone Camera</span>
                </div>
            </div>

            <hr style="border: 0; border-top: 1px solid rgba(255,255,255,0.1); margin: 20px 0;" />

            <div>
                <h3 style="color: #ffffff; font-size: 14px; margin: 0 0 6px;">🍎 Apple iOS Shortcut (1-Tap Widget / Siri / Action Button)</h3>
                <p style="color: #94a3b8; font-size: 12px; margin: 0 0 10px;">
                    Want to publish via Siri voice or an iPhone Action Button? Create an iOS Shortcut with <strong>Get Contents of URL</strong> pointing to:
                </p>
                <code style="background: rgba(0,0,0,0.3); color: #a5f3fc; padding: 4px 8px; border-radius: 4px; font-size: 12px; word-break: break-all;">
                    POST <?php echo esc_html( home_url( '/wp-json/ipob-publisher/v1/trigger' ) ); ?> with header
                    Authorization: Bearer &lt;Secret Mobile API Key&gt; (never put the key in the URL)
                </code>
            </div>
        </div>

        <!-- CONFIGURATION SETTINGS -->
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 24px;">
            <h2 style="margin-top: 0; font-size: 18px; color: #0f172a;">GitHub Dispatch Credentials</h2>
            <p style="color: #64748b; font-size: 13px;">
                Required to enable the cloud dispatcher from WordPress and your phone. Stored securely in your WordPress database.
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
                            <p class="description">Requires <code>repo</code> and <code>workflow</code> permissions to dispatch GitHub Actions.</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_daily_cap">Daily Target Posts</label></th>
                        <td>
                            <input name="ipob_publisher_daily_cap" type="number" id="ipob_publisher_daily_cap" value="<?php echo esc_attr( $cap ); ?>" class="small-text" min="1" max="50" />
                            <p class="description">Target post quota per IST calendar day (Default: 10).</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_watchdog_enabled">Automated Fallback Watchdog</label></th>
                        <td>
                            <label>
                                <input name="ipob_publisher_watchdog_enabled" type="checkbox" id="ipob_publisher_watchdog_enabled" value="1" <?php checked( '1', $watchdog_enabled ); ?> />
                                Automatically dispatch GitHub Actions if scheduled cron is dropped or delayed > 65 minutes
                            </label>
                            <p class="description">Guarantees posts stay distributed across 07:00–23:00 IST even during GitHub runner delays.</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_watchdog_gap">Watchdog Inactivity Threshold</label></th>
                        <td>
                            <input name="ipob_publisher_watchdog_gap" type="number" id="ipob_publisher_watchdog_gap" value="<?php echo esc_attr( $watchdog_gap ); ?>" class="small-text" min="30" max="180" /> minutes
                            <p class="description">Max minutes without a published post during active hours before watchdog triggers (Default: 65).</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_observer_enabled">Publishing observer (L2)</label></th>
                        <td>
                            <label>
                                <input name="ipob_publisher_observer_enabled" type="checkbox" id="ipob_publisher_observer_enabled" value="1" <?php checked( '1', get_option( 'ipob_publisher_observer_enabled', '1' ) ); ?> />
                                Every 5 min: re-dispatch GitHub at :25 with the fix, publish an evergreen IPO guide itself at :40 if the slot is still empty
                            </label>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_gemini_key">Gemini API key</label></th>
                        <td>
                            <input name="ipob_publisher_gemini_key" type="password" id="ipob_publisher_gemini_key" value="" autocomplete="off" class="regular-text" placeholder="<?php echo ipob_publisher_gemini_key() ? 'saved (leave empty to keep)' : 'paste key from Google AI Studio'; ?>" />
                            <p class="description">Used only by the observer's evergreen fallback post. Never shown again after saving.</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_alert_email">Alert email</label></th>
                        <td>
                            <input name="ipob_publisher_alert_email" type="email" id="ipob_publisher_alert_email" value="<?php echo esc_attr( get_option( 'ipob_publisher_alert_email', get_option( 'admin_email' ) ) ); ?>" class="regular-text" />
                            <p class="description">One email per gap when a slot ends with no post from any publisher.</p>
                        </td>
                    </tr>
                    <tr>
                        <th scope="row"><label for="ipob_publisher_api_key">Secret Mobile API Key</label></th>
                        <td>
                            <input name="ipob_publisher_api_key" type="text" id="ipob_publisher_api_key" value="<?php echo esc_attr( $api_key ); ?>" class="regular-text" />
                            <p class="description">Only for Apple iOS Shortcuts, sent as the header <code>Authorization: Bearer &lt;key&gt;</code> with a POST. Never put it in a URL. The phone page itself needs a WordPress admin login.</p>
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
 * Render Standalone Mobile iOS PWA App
 */
function ipob_publisher_render_mobile_app( $authorized, $key ) {
    $now_ist   = ipob_publisher_get_ist_time();
    $hour      = intval( $now_ist->format( 'G' ) );
    $in_window = ( $hour >= 7 && $hour <= 23 );
    $count     = ipob_publisher_get_today_count();
    $cap       = intval( get_option( 'ipob_publisher_daily_cap', 21 ) );
    $pct       = min( 100, round( ( $count / max( 1, $cap ) ) * 100 ) );
    $latest    = ipob_publisher_get_latest_post();
    $trigger_url = home_url( '/wp-json/ipob-publisher/v1/trigger' );
    $status_url  = home_url( '/wp-json/ipob-publisher/v1/status' );

    header( 'Content-Type: text/html; charset=UTF-8' );
    ?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
    <title>IPO Publisher</title>
    <!-- iOS PWA Meta Tags -->
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="apple-mobile-web-app-title" content="IPO Publisher">
    <meta name="theme-color" content="#090d16">
    <link rel="apple-touch-icon" href="https://ipobulletin.com/wp-content/uploads/2026/09/cropped-ipobulletin-favicon-192x192.png">
    
    <style>
        :root {
            --bg: #090d16;
            --card-bg: #111827;
            --card-border: #1f2937;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent-blue: #38bdf8;
            --accent-green: #10b981;
            --accent-glow: rgba(56, 189, 248, 0.25);
        }
        * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
        body {
            margin: 0;
            padding: env(safe-area-inset-top, 20px) 16px env(safe-area-inset-bottom, 24px);
            background: var(--bg);
            color: var(--text-main);
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 0 16px;
        }
        .brand {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .brand-icon {
            width: 38px;
            height: 38px;
            background: linear-gradient(135deg, #2563eb, #38bdf8);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            box-shadow: 0 4px 12px rgba(37,99,235,0.4);
        }
        .brand-text h1 {
            margin: 0;
            font-size: 17px;
            font-weight: 700;
            letter-spacing: -0.3px;
        }
        .brand-text span {
            font-size: 11px;
            color: var(--text-muted);
        }
        .status-pill {
            font-size: 11px;
            font-weight: 600;
            padding: 5px 10px;
            border-radius: 9999px;
            background: <?php echo $in_window ? 'rgba(16, 185, 129, 0.15)' : 'rgba(148, 163, 184, 0.15)'; ?>;
            color: <?php echo $in_window ? '#34d399' : '#94a3b8'; ?>;
            border: 1px solid <?php echo $in_window ? 'rgba(16, 185, 129, 0.3)' : 'rgba(148, 163, 184, 0.3)'; ?>;
            display: flex;
            align-items: center;
            gap: 5px;
        }
        .card {
            background: var(--card-bg);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            padding: 18px;
            margin-bottom: 16px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }
        .progress-header {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 10px;
        }
        .progress-count {
            font-size: 38px;
            font-weight: 800;
            letter-spacing: -1px;
            color: #ffffff;
        }
        .progress-count small {
            font-size: 15px;
            font-weight: 500;
            color: var(--text-muted);
        }
        .progress-bar-bg {
            background: #1e293b;
            height: 10px;
            border-radius: 5px;
            overflow: hidden;
            margin-bottom: 8px;
        }
        .progress-bar-fill {
            background: linear-gradient(90deg, #3b82f6, #38bdf8);
            height: 100%;
            width: <?php echo esc_attr( $pct ); ?>%;
            transition: width 0.5s ease;
        }
        .input-group {
            margin-bottom: 16px;
        }
        .input-group label {
            display: block;
            font-size: 12px;
            font-weight: 600;
            color: var(--text-muted);
            margin-bottom: 6px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .input-field {
            width: 100%;
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 14px 16px;
            color: #ffffff;
            font-size: 15px;
            outline: none;
            transition: border-color 0.2s;
        }
        .input-field:focus {
            border-color: var(--accent-blue);
            box-shadow: 0 0 0 3px var(--accent-glow);
        }
        .btn-publish {
            width: 100%;
            background: linear-gradient(135deg, #2563eb, #0284c7);
            color: #ffffff;
            border: none;
            border-radius: 14px;
            padding: 16px;
            font-size: 16px;
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 4px 18px rgba(37,99,235,0.4);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            transition: transform 0.1s, opacity 0.2s;
        }
        .btn-publish:active {
            transform: scale(0.98);
        }
        .btn-publish:disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
        .alert-box {
            display: none;
            padding: 14px;
            border-radius: 12px;
            margin-bottom: 16px;
            font-size: 13px;
            line-height: 1.4;
        }
        .alert-box.success {
            display: block;
            background: rgba(16, 185, 129, 0.15);
            border: 1px solid #10b981;
            color: #a7f3d0;
        }
        .alert-box.error {
            display: block;
            background: rgba(239, 68, 68, 0.15);
            border: 1px solid #ef4444;
            color: #fca5a5;
        }
        .latest-title {
            font-size: 14px;
            font-weight: 600;
            margin: 6px 0;
            line-height: 1.4;
        }
        .latest-title a {
            color: var(--accent-blue);
            text-decoration: none;
        }
        .footer-note {
            text-align: center;
            font-size: 11px;
            color: #64748b;
            padding-top: 12px;
        }
    </style>
</head>
<body>
    <div>
        <div class="header">
            <div class="brand">
                <div class="brand-icon">🚀</div>
                <div class="brand-text">
                    <h1>IPO Publisher</h1>
                    <span>Cloud Article Dispatcher</span>
                </div>
            </div>
            <div class="status-pill">
                <?php echo $in_window ? '● ACTIVE' : '🌙 RESTING'; ?>
            </div>
        </div>

        <div id="alertMsg" class="alert-box"></div>

        <!-- PROGRESS CARD -->
        <div class="card">
            <div class="progress-header">
                <div>
                    <div style="font-size: 11px; text-transform: uppercase; color: var(--text-muted); font-weight: 600;">Today's Published</div>
                    <div class="progress-count" id="countDisplay"><?php echo esc_html( $count ); ?> <small>/ <?php echo esc_html( $cap ); ?> posts</small></div>
                </div>
                <div style="text-align: right; font-size: 12px; color: var(--accent-blue); font-weight: 600;" id="pctDisplay">
                    <?php echo esc_html( $pct ); ?>% target
                </div>
            </div>
            <div class="progress-bar-bg">
                <div class="progress-bar-fill" id="progressFill"></div>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 11px; color: var(--text-muted);">
                <span>07:00 – 23:00 IST</span>
                <span id="istClock"><?php echo esc_html( $now_ist->format( 'h:i A' ) ); ?> IST</span>
            </div>
        </div>

        <!-- ACTION CARD -->
        <div class="card">
            <div class="input-group">
                <label for="customTopic">Custom Topic / IPO Focus (Optional)</label>
                <input type="text" id="customTopic" class="input-field" placeholder="e.g. Swiggy IPO, Tata Capital allotment..." autocomplete="off">
            </div>

            <button id="btnPublish" class="btn-publish" onclick="triggerPublish()">
                <span>🚀</span>
                <span id="btnText">Publish Post Now</span>
            </button>
        </div>

        <!-- LATEST POST CARD -->
        <div class="card" style="padding: 14px 18px;">
            <div style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--text-muted);">Latest Live Post</div>
            <div class="latest-title" id="latestPostTitle">
                <?php if ( $latest ) : ?>
                    <a href="<?php echo esc_url( $latest['url'] ); ?>" target="_blank"><?php echo esc_html( $latest['title'] ); ?> ↗</a>
                <?php else : ?>
                    <span style="color: var(--text-muted);">No posts published today yet</span>
                <?php endif; ?>
            </div>
            <div style="font-size: 11px; color: var(--text-muted);" id="latestPostTime">
                <?php if ( $latest ) : ?>
                    Published at <?php echo esc_html( $latest['time_ist'] ); ?> IST
                <?php endif; ?>
            </div>
        </div>
    </div>

    <div class="footer-note">
        💡 To install on iPhone: Tap <strong>Share</strong> ⎋ → <strong>Add to Home Screen</strong>.<br>
        Autonomous 24/7 AI Engine • Team IPO Bulletin
    </div>

    <script>
        const NONCE = "<?php echo esc_js( wp_create_nonce( 'wp_rest' ) ); ?>";
        const TRIGGER_URL = "<?php echo esc_url( $trigger_url ); ?>";
        const STATUS_URL  = "<?php echo esc_url( $status_url ); ?>";

        function showAlert(msg, isSuccess) {
            const el = document.getElementById('alertMsg');
            el.className = 'alert-box ' + (isSuccess ? 'success' : 'error');
            el.innerHTML = msg;
            el.style.display = 'block';
            window.scrollTo({ top: 0, behavior: 'smooth' });
        }

        async function triggerPublish() {
            const btn = document.getElementById('btnPublish');
            const btnText = document.getElementById('btnText');
            const topic = document.getElementById('customTopic').value.trim();

            btn.disabled = true;
            btnText.innerText = '⚡ Dispatching Cloud Engine...';

            if (navigator.vibrate) {
                navigator.vibrate([40, 60, 40]);
            }

            try {
                const response = await fetch(TRIGGER_URL, {
                    method: 'POST',
                    credentials: 'same-origin',
                    headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': NONCE },
                    body: JSON.stringify({ topic: topic })
                });

                const data = await response.json();
                if (data.success) {
                    showAlert('🎉 <strong>Dispatched successfully!</strong> Vertex AI is drafting your post in the cloud. It will publish to the live site in ~2-3 minutes.', true);
                    document.getElementById('customTopic').value = '';
                } else {
                    showAlert('⚠️ <strong>Dispatch Failed:</strong> ' + (data.message || 'Unknown error'), false);
                }
            } catch (err) {
                showAlert('⚠️ <strong>Network Error:</strong> Could not connect to WordPress API.', false);
            } finally {
                btn.disabled = false;
                btnText.innerText = 'Publish Post Now';
            }
        }

        // Auto-refresh metrics every 30 seconds
        async function refreshStatus() {
            try {
                const res = await fetch(STATUS_URL, { credentials: 'same-origin', headers: { 'X-WP-Nonce': NONCE } });
                if (res.ok) {
                    const data = await res.json();
                    if (data.success) {
                        const count = data.today_count;
                        const target = data.target;
                        const pct = Math.min(100, Math.round((count / Math.max(1, target)) * 100));
                        document.getElementById('countDisplay').innerHTML = count + ' <small>/ ' + target + ' posts</small>';
                        document.getElementById('pctDisplay').innerText = pct + '% target';
                        document.getElementById('progressFill').style.width = pct + '%';
                        if (data.latest_post) {
                            document.getElementById('latestPostTitle').innerHTML = '<a href="' + data.latest_post.url + '" target="_blank">' + data.latest_post.title + ' ↗</a>';
                            document.getElementById('latestPostTime').innerText = 'Published at ' + data.latest_post.time_ist + ' IST';
                        }
                    }
                }
            } catch (e) {}
        }
        setInterval(refreshStatus, 30000);
    </script>
</body>
</html>
    <?php
}

/**
 * REST API Endpoints for Headless Monitoring & Dispatch
 */
add_action( 'rest_api_init', function () {
    // GET /wp-json/ipob-publisher/v1/status
    register_rest_route( 'ipob-publisher/v1', '/status', array(
        'methods'             => 'GET',
        'callback'            => function () {
            $now_ist   = ipob_publisher_get_ist_time();
            $hour      = intval( $now_ist->format( 'G' ) );
            $count     = ipob_publisher_get_today_count();
            $cap       = intval( get_option( 'ipob_publisher_daily_cap', 21 ) );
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
        'permission_callback' => 'ipob_publisher_admin_only',
    ) );

    // POST /wp-json/ipob-publisher/v1/trigger  (admin cookie + nonce, or Authorization: Bearer <key>)
    register_rest_route( 'ipob-publisher/v1', '/trigger', array(
        'methods'             => 'POST',
        'callback'            => function ( WP_REST_Request $request ) {
            if ( ! ipob_publisher_is_authorized( ipob_publisher_header_key( $request ) ) ) {
                return new WP_Error( 'unauthorized', 'Log in as an administrator, or send the key as Authorization: Bearer <key>.', array( 'status' => 403 ) );
            }

            $topic = sanitize_text_field( (string) $request->get_param( 'topic' ) );
            $result = ipob_publisher_dispatch_github( $topic, false, array( 'source' => 'wp-phone' ) );

            if ( is_wp_error( $result ) ) {
                return rest_ensure_response( array(
                    'success' => false,
                    'message' => $result->get_error_message(),
                ) );
            }

            return rest_ensure_response( array(
                'success' => true,
                'message' => 'Publish run dispatched successfully on GitHub Actions.',
                'topic'   => $topic ? sanitize_text_field( $topic ) : 'Auto-curated breaking news',
            ) );
        },
        'permission_callback' => '__return_true',
    ) );

    // GET /wp-json/ipob-publisher/v1/watchdog (status) / POST with run=1 (administrators only)
    register_rest_route( 'ipob-publisher/v1', '/watchdog', array(
        'methods'             => array( 'GET', 'POST' ),
        'callback'            => function ( WP_REST_Request $request ) {
            if ( 'POST' === $request->get_method() && $request->get_param( 'run' ) === '1' ) {
                ipob_publisher_run_watchdog();
            }
            return rest_ensure_response( array(
                'success'  => true,
                'status'   => get_option( 'ipob_publisher_last_watchdog_status', 'No run logged' ),
                'last_run' => get_option( 'ipob_publisher_last_watchdog_run', '' ),
                'enabled'  => get_option( 'ipob_publisher_watchdog_enabled', '1' ),
            ) );
        },
        'permission_callback' => 'ipob_publisher_admin_only',
    ) );
} );
