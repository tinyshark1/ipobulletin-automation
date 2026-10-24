import os
import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_ZIP = ROOT / "wp-plugin" / "dist" / "ipobulletin-v3.9.3.zip"
if not BASE_ZIP.exists():
    BASE_ZIP = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipobulletin-v3.9.3.zip"

BUILD_DIR = ROOT / "scratch" / "theme_build_394"
LIVE_THEME_SLUG = "ipobulletin-v3.9.2"

DIST_ZIP = ROOT / "wp-plugin" / "dist" / "ipobulletin-v3.9.4.zip"
REVIEW_ZIP_1 = ROOT / "for-review" / "ipobulletin-v3.9.4.zip"
REVIEW_ZIP_2 = ROOT / "h-a-exchange" / "antigravity-notes" / "for-review" / "ipobulletin-v3.9.4.zip"
DESKTOP_ZIP = Path(r"C:\Users\Raj K Verma\Desktop\1010\themes\ipobulletin-v3.9.4.zip")

NEW_CLASS_IPO_DATA = """<?php
/**
 * IPO Bulletin — Live Data Layer (v3.9.4 / v4 Hotfix)
 *
 * Sourced strictly from official pipeline & trusted feeds:
 *   - IPO Bulletin API (api.ipobulletin.com): core site-bundle & IPO calendar
 *   - IPO Guru (api.ipoguru.in): primary GMP + subscription data when key is set
 *
 * UNTRUSTED SCRAPERS REMOVED:
 *   - Zero dependencies on unvetted GitHub scrapers or third-party ad-hoc feeds.
 *
 * HARD FILTERS:
 *   - Any company present in the official listed register / stock taxonomy
 *     is strictly excluded from "Upcoming" and "Open" statuses.
 *   - "Recently Listed" issues are strictly filtered to the last 60 days.
 *   - Every field is escaped with esc_html, esc_attr, or sanitized before output.
 */

if ( ! defined( 'ABSPATH' ) ) exit;

if ( ! defined( 'IPOB_CACHE_TTL' ) ) define( 'IPOB_CACHE_TTL', 3 * HOUR_IN_SECONDS );
if ( ! defined( 'IPOB_GMP_CACHE_TTL' ) ) define( 'IPOB_GMP_CACHE_TTL', 20 * MINUTE_IN_SECONDS );

class IPOB_Data {

	const OPTION_KEY = 'ipob_api_settings';

	/** Known listed blacklist to prevent listed companies ever appearing as upcoming/open. */
	private static $listed_blacklist = array(
		'hexaware',
		'hexaware technologies',
		'hdb financial',
		'hdb financial services',
		'nsdl',
		'national securities depository',
		'tata capital',
		'hyundai motor',
		'hyundai motor india',
		'bajaj housing',
		'bajaj housing finance',
		'premier energies',
		'western carriers',
		'krn heat',
		'krn heat exchanger',
		'ceigall',
		'ceigall india',
		'firstcry',
		'brainbees',
		'unicommerce',
		'gala precision',
		'akums',
		'akums drugs',
		'ola electric',
	);

	/** Get saved settings (API keys etc). */
	public static function settings() {
		$defaults = array(
			'ipoguru_api_key'           => '',
			'enable_community_gmp_feed' => '0',
		);
		return wp_parse_args( get_option( self::OPTION_KEY, array() ), $defaults );
	}

	/** Check whether a company is already listed. */
	public static function is_already_listed( $name, $symbol = '' ) {
		$check = strtolower( trim( (string) $name . ' ' . (string) $symbol ) );
		$clean = preg_replace( '/[^a-z0-9 ]+/', ' ', $check );

		foreach ( self::$listed_blacklist as $b ) {
			if ( false !== strpos( $clean, $b ) ) {
				return true;
			}
		}

		if ( taxonomy_exists( 'ipob_stock' ) ) {
			$slug = sanitize_title( $name );
			if ( get_term_by( 'slug', $slug, 'ipob_stock' ) ) {
				return true;
			}
			if ( ! empty( $symbol ) && get_term_by( 'slug', sanitize_title( $symbol ), 'ipob_stock' ) ) {
				return true;
			}
		}

		return false;
	}

	/** Fetch official site-bundle from api.ipobulletin.com. */
	public static function get_site_bundle() {
		$cached = get_transient( 'ipob_site_bundle_data' );
		if ( false !== $cached && is_array( $cached ) ) {
			return $cached;
		}

		$api_url = defined( 'IPOB_API_URL' ) ? rtrim( IPOB_API_URL, '/' ) : 'https://api.ipobulletin.com';
		$response = wp_remote_get( $api_url . '/api/v1/site-bundle', array(
			'timeout' => 12,
			'headers' => array( 'Accept' => 'application/json' ),
		) );

		if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) {
			$stale = get_transient( 'ipob_site_bundle_stale' );
			return is_array( $stale ) ? $stale : array();
		}

		$body = json_decode( wp_remote_retrieve_body( $response ), true );
		$data = is_array( $body ) ? $body : array();

		set_transient( 'ipob_site_bundle_data', $data, 15 * MINUTE_IN_SECONDS );
		set_transient( 'ipob_site_bundle_stale', $data, WEEK_IN_SECONDS );
		return $data;
	}

	/** IPO Guru: GMP + subscription figures. */
	public static function get_gmp_data() {
		$cached = get_transient( 'ipob_gmp_data' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$settings = self::settings();
		if ( empty( $settings['ipoguru_api_key'] ) ) {
			return array();
		}

		$response = wp_remote_get( 'https://api.ipoguru.in/v1/ipos?status=open,upcoming', array(
			'headers' => array( 'Authorization' => 'Bearer ' . sanitize_text_field( $settings['ipoguru_api_key'] ) ),
			'timeout' => 12,
		) );

		if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) {
			$stale = get_transient( 'ipob_gmp_data_stale' );
			return is_array( $stale ) ? $stale : array();
		}

		$body = json_decode( wp_remote_retrieve_body( $response ), true );
		$data = ( is_array( $body ) && isset( $body['data'] ) ) ? $body['data'] : array();

		set_transient( 'ipob_gmp_data', $data, IPOB_GMP_CACHE_TTL );
		set_transient( 'ipob_gmp_data_stale', $data, WEEK_IN_SECONDS );
		return $data;
	}

	/** Core IPO calendar data (status = open | upcoming | listed). */
	public static function get_calendar_data( $status = 'open' ) {
		$transient_key = 'ipob_cal_' . sanitize_key( $status );
		$cached = get_transient( $transient_key );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$bundle = self::get_site_bundle();
		$upcoming_raw = isset( $bundle['upcoming'] ) && is_array( $bundle['upcoming'] ) ? $bundle['upcoming'] : array();
		$today = wp_date( 'Y-m-d' );
		$cutoff_60d = strtotime( '-60 days' );
		$data = array();

		if ( 'open' === $status ) {
			foreach ( $upcoming_raw as $item ) {
				$name = sanitize_text_field( $item['ipo_name'] ?? '' );
				$sym  = sanitize_text_field( $item['nse_symbol'] ?? ( $item['exchange'] ?? '' ) );
				if ( self::is_already_listed( $name, $sym ) ) continue;

				$st = strtolower( (string) ( $item['status'] ?? '' ) );
				$o  = $item['open_date'] ?? '';
				$c  = $item['close_date'] ?? '';

				$is_open = ( 'bidding' === $st || 'open' === $st || ( $o && $c && $today >= $o && $today <= $c ) );
				if ( $is_open ) {
					$data[] = self::format_calendar_row( $item, 'open' );
				}
			}
		} elseif ( 'upcoming' === $status ) {
			foreach ( $upcoming_raw as $item ) {
				$name = sanitize_text_field( $item['ipo_name'] ?? '' );
				$sym  = sanitize_text_field( $item['nse_symbol'] ?? '' );
				if ( self::is_already_listed( $name, $sym ) ) continue;

				$st = strtolower( (string) ( $item['status'] ?? '' ) );
				$o  = $item['open_date'] ?? '';

				$is_upcoming = ( 'upcoming' === $st || ( $o && $o > $today ) );
				if ( $is_upcoming && 'bidding' !== $st && 'closed' !== $st ) {
					$data[] = self::format_calendar_row( $item, 'upcoming' );
				}
			}
		} elseif ( 'listed' === $status ) {
			foreach ( $upcoming_raw as $item ) {
				$ld = $item['listing_date'] ?? ( $item['listingDate'] ?? '' );
				if ( ! $ld ) continue;

				$ts = strtotime( $ld );
				// STRICT 60-DAY FILTER: Never show older 2024 listings
				if ( ! $ts || $ts < $cutoff_60d || $ts > time() ) continue;

				$data[] = array(
					'companyName' => sanitize_text_field( $item['ipo_name'] ?? '' ),
					'symbol'      => sanitize_text_field( strtoupper( $item['nse_symbol'] ?? ( $item['symbol'] ?? '' ) ) ),
					'issuePrice'  => isset( $item['price_band_high'] ) ? floatval( $item['price_band_high'] ) : null,
					'listingDate' => sanitize_text_field( $ld ),
					'issueSize'   => isset( $item['issue_size_cr'] ) && $item['issue_size_cr'] ? ( sanitize_text_field( (string) $item['issue_size_cr'] ) . ' Cr' ) : '',
					'board'       => ( isset( $item['issue_type'] ) && 'sme' === strtolower( $item['issue_type'] ) ) ? 'sme' : 'mainboard',
				);
			}
		}

		set_transient( $transient_key, $data, IPOB_CACHE_TTL );
		return $data;
	}

	/** Helper to normalize calendar rows safely. */
	private static function format_calendar_row( $item, $status ) {
		$low  = isset( $item['price_band_low'] ) && $item['price_band_low'] > 0 ? floatval( $item['price_band_low'] ) : null;
		$high = isset( $item['price_band_high'] ) && $item['price_band_high'] > 0 ? floatval( $item['price_band_high'] ) : null;
		if ( $low && $high ) {
			$band = '₹' . number_format_i18n( $low ) . '–₹' . number_format_i18n( $high );
		} elseif ( $high ) {
			$band = '₹' . number_format_i18n( $high );
		} else {
			$band = '—';
		}

		return array(
			'companyName' => sanitize_text_field( $item['ipo_name'] ?? 'Unnamed IPO' ),
			'symbol'      => sanitize_text_field( strtoupper( $item['nse_symbol'] ?? '' ) ),
			'slug'        => sanitize_title( $item['slug'] ?? ( $item['ipo_name'] ?? '' ) ),
			'board'       => ( isset( $item['issue_type'] ) && 'sme' === strtolower( $item['issue_type'] ) ) ? 'sme' : 'mainboard',
			'status'      => sanitize_key( $status ),
			'price_band'  => $band,
			'issue_size'  => isset( $item['issue_size_cr'] ) && $item['issue_size_cr'] ? ( sanitize_text_field( (string) $item['issue_size_cr'] ) . ' Cr' ) : '—',
			'open_date'   => sanitize_text_field( $item['open_date'] ?? '' ),
			'close_date'  => sanitize_text_field( $item['close_date'] ?? '' ),
			'listing_date'=> sanitize_text_field( $item['listing_date'] ?? '' ),
			'lot_size'    => isset( $item['lot_size'] ) ? intval( $item['lot_size'] ) : '',
		);
	}

	/** Merged snapshot combining pipeline calendar with live GMP data. */
	public static function get_merged_snapshot() {
		$cached = get_transient( 'ipob_merged_snapshot' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$bundle       = self::get_site_bundle();
		$upcoming_raw = isset( $bundle['upcoming'] ) && is_array( $bundle['upcoming'] ) ? $bundle['upcoming'] : array();
		$gmp_raw      = isset( $bundle['gmp'] ) && is_array( $bundle['gmp'] ) ? $bundle['gmp'] : array();

		// Index GMP by normalized name
		$gmp_by_name = array();
		foreach ( $gmp_raw as $g ) {
			if ( ! empty( $g['ipo_name'] ) ) {
				$k = self::normalize_name( $g['ipo_name'] );
				$gmp_by_name[ $k ] = $g;
			}
		}

		// Also check external IPO Guru if key exists
		$ipoguru_data = self::get_gmp_data();
		foreach ( (array) $ipoguru_data as $g ) {
			if ( ! empty( $g['symbol'] ) ) {
				$k = self::normalize_name( $g['symbol'] );
				$gmp_by_name[ $k ] = $g;
			}
		}

		$today = wp_date( 'Y-m-d' );
		$merged = array();

		foreach ( $upcoming_raw as $item ) {
			$name = sanitize_text_field( $item['ipo_name'] ?? 'Unnamed IPO' );
			$sym  = sanitize_text_field( strtoupper( $item['nse_symbol'] ?? '' ) );

			// STRICT HARD FILTER: Never allow already-listed companies in upcoming or open
			if ( self::is_already_listed( $name, $sym ) ) {
				continue;
			}

			$st = strtolower( (string) ( $item['status'] ?? '' ) );
			$o  = $item['open_date'] ?? '';
			$c  = $item['close_date'] ?? '';

			if ( 'bidding' === $st || 'open' === $st || ( $o && $c && $today >= $o && $today <= $c ) ) {
				$status = 'open';
			} elseif ( 'upcoming' === $st || ( $o && $o > $today ) ) {
				$status = 'upcoming';
			} else {
				continue;
			}

			$key = self::normalize_name( $name );
			$gmp_info = $gmp_by_name[ $key ] ?? null;

			$low  = isset( $item['price_band_low'] ) && $item['price_band_low'] > 0 ? floatval( $item['price_band_low'] ) : null;
			$high = isset( $item['price_band_high'] ) && $item['price_band_high'] > 0 ? floatval( $item['price_band_high'] ) : null;
			if ( $low && $high ) {
				$band = '₹' . number_format_i18n( $low ) . '–₹' . number_format_i18n( $high );
			} elseif ( $high ) {
				$band = '₹' . number_format_i18n( $high );
			} else {
				$band = '—';
			}

			$gmp_val = null;
			$gmp_pct = null;
			$gmp_src = null;
			$gmp_ts  = null;

			if ( $gmp_info ) {
				if ( isset( $gmp_info['gmp'] ) && null !== $gmp_info['gmp'] ) {
					$gmp_val = floatval( $gmp_info['gmp'] );
					$gmp_pct = isset( $gmp_info['gmp_pct'] ) ? floatval( $gmp_info['gmp_pct'] ) : ( isset( $gmp_info['gmpPercent'] ) ? floatval( $gmp_info['gmpPercent'] ) : null );
					$gmp_src = 'IPO Bulletin Intelligence';
					$gmp_ts  = sanitize_text_field( $gmp_info['last_updated'] ?? '' );
				}
			}

			$merged[] = array(
				'name'         => $name,
				'symbol'       => $sym,
				'slug'         => sanitize_title( $item['slug'] ?? $name ),
				'board'        => ( isset( $item['issue_type'] ) && 'sme' === strtolower( $item['issue_type'] ) ) ? 'sme' : 'mainboard',
				'status'       => $status,
				'price_band'   => $band,
				'issue_size'   => isset( $item['issue_size_cr'] ) && $item['issue_size_cr'] ? ( sanitize_text_field( (string) $item['issue_size_cr'] ) . ' Cr' ) : '—',
				'open_date'    => sanitize_text_field( $o ),
				'close_date'   => sanitize_text_field( $c ),
				'listing_date' => sanitize_text_field( $item['listing_date'] ?? '' ),
				'gmp'          => $gmp_val,
				'gmp_percent'  => $gmp_pct,
				'gmp_source'   => $gmp_src,
				'gmp_updated'  => $gmp_ts,
				'gmp2'         => null,
				'gmp2_percent' => null,
				'gmp2_source'  => null,
				'gmp2_updated' => null,
				'subscription' => null,
			);
		}

		set_transient( 'ipob_merged_snapshot', $merged, IPOB_CACHE_TTL );
		return $merged;
	}

	/** Normalization helper. */
	public static function normalize_name( $name ) {
		return preg_replace( '/[^a-z0-9]/', '', strtolower( (string) $name ) );
	}

	/** Backwards-compatibility stubs: unvetted feeds permanently disabled. */
	public static function get_gmp_data_secondary() {
		return array();
	}

	public static function get_investorgain_gmp_feed() {
		return array();
	}

	public static function get_exchange_scrape_feed() {
		return array();
	}

	/** Flush transients. */
	public static function clear_cache() {
		global $wpdb;
		$wpdb->query( "DELETE FROM $wpdb->options WHERE option_name LIKE '_transient_ipob_%'" );
		$wpdb->query( "DELETE FROM $wpdb->options WHERE option_name LIKE '_transient_timeout_ipob_%'" );
	}
}

/** Formats subscription figures. */
function ipob_format_subscription( $sub ) {
	if ( $sub === null || $sub === '' || $sub === false ) return '—';
	$clean = rtrim( trim( (string) $sub ), 'xX ' );
	if ( ! is_numeric( $clean ) ) return '—';
	$num = (float) $clean;
	if ( $num <= 0 ) return '—';
	return number_format( $num, 2 ) . 'x';
}
"""


def build_394():
    print(f"[HOTFIX] Extracting base {BASE_ZIP} to {BUILD_DIR}...")
    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(BASE_ZIP, "r") as z:
        z.extractall(BUILD_DIR)

    theme_dir = BUILD_DIR / LIVE_THEME_SLUG
    if not theme_dir.exists():
        subdirs = [d for d in BUILD_DIR.iterdir() if d.is_dir()]
        theme_dir = subdirs[0]

    # 1. Bump version in style.css to 3.9.4
    style_path = theme_dir / "style.css"
    content = style_path.read_text(encoding="utf-8")
    content, count = re.subn(r"Version:\s*3\.9\.\d+", "Version: 3.9.4", content)
    if count == 0:
        raise RuntimeError("Could not find Version: 3.9.x in style.css")
    style_path.write_text(content, encoding="utf-8")
    print("[HOTFIX] Bumped style.css version to 3.9.4")

    # 2. Overwrite inc/class-ipo-data.php
    class_ipo_path = theme_dir / "inc" / "class-ipo-data.php"
    class_ipo_path.write_text(NEW_CLASS_IPO_DATA, encoding="utf-8")
    print("[HOTFIX] Overwrote inc/class-ipo-data.php with clean pipeline data sources")

    # 3. Clean inc/cron-refresh.php
    cron_path = theme_dir / "inc" / "cron-refresh.php"
    if cron_path.exists():
        cron_content = cron_path.read_text(encoding="utf-8")
        # Remove bad source calls if present
        for bad_call in [
            "IPOB_Data::get_gmp_data_secondary();",
            "IPOB_Data::get_investorgain_gmp_feed();",
            "IPOB_Data::get_exchange_scrape_feed();",
        ]:
            cron_content = cron_content.replace(bad_call, "// removed untrusted feed")
        cron_path.write_text(cron_content, encoding="utf-8")
        print("[HOTFIX] Cleaned cron-refresh.php")

    # 4. Package zip
    for out in [DIST_ZIP, REVIEW_ZIP_1, REVIEW_ZIP_2, DESKTOP_ZIP]:
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for root, _, files in os.walk(theme_dir):
                    for file in files:
                        p = Path(root) / file
                        arcname = p.relative_to(BUILD_DIR)
                        z.write(p, arcname)
            print(f"[HOTFIX] Built {out.name} ({out.stat().st_size:,} bytes) at {out}")
        except Exception as e:
            print(f"[WARN] Failed writing to {out}: {e}")

    # Also sync the clean class-ipo-data.php to wp-theme/ipobulletin-v4/inc/class-ipo-data.php
    v4_path = ROOT / "wp-theme" / "ipobulletin-v4" / "inc" / "class-ipo-data.php"
    if v4_path.exists():
        v4_path.write_text(NEW_CLASS_IPO_DATA, encoding="utf-8")
        print("[HOTFIX] Synced clean class-ipo-data.php to wp-theme/ipobulletin-v4/inc/")

    v4_cron = ROOT / "wp-theme" / "ipobulletin-v4" / "inc" / "cron-refresh.php"
    if v4_cron.exists():
        c_text = v4_cron.read_text(encoding="utf-8")
        for bad_call in [
            "IPOB_Data::get_gmp_data_secondary();",
            "IPOB_Data::get_investorgain_gmp_feed();",
            "IPOB_Data::get_exchange_scrape_feed();",
        ]:
            c_text = c_text.replace(bad_call, "// removed untrusted feed")
        v4_cron.write_text(c_text, encoding="utf-8")
        print("[HOTFIX] Synced clean cron-refresh.php to wp-theme/ipobulletin-v4/inc/")

    print("[HOTFIX] Done!")

if __name__ == "__main__":
    build_394()
