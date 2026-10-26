<?php
/**
 * IPO Bulletin — Live Data Layer (v4.0.0-rc9)
 *
 * Blends high-availability multi-source primary feeds with official pipeline:
 *   - Official Site Bundle (api.ipobulletin.com) with long-lived stale fallback
 *   - Exchange Scrape Official Feed (krupashree1996/ipo-exchange-scrape)
 *   - Community GMP & Facts Feed (awesome-et/IPOFetch)
 *   - IPO Alerts Core Calendar (api.ipoalerts.in)
 *   - IPO Guru (api.ipoguru.in) when key configured
 *
 * DATA-TRUST & QUALITY ENFORCEMENT:
 *   - is_already_listed(): Strict blacklist & stock taxonomy check excludes
 *     all listed entities (Hexaware, Tata Capital, Hyundai, etc.) from Upcoming and Open.
 *   - 60-day cutoff for listed IPOs prevents displaying outdated historical issues.
 *   - Stale fallback transients (WEEK_IN_SECONDS) guarantee that 429 rate limits
 *     or temporary upstream hiccups NEVER wipe out live calendar/GMP rows.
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

	/** Get saved settings. */
	public static function settings() {
		$defaults = array(
			'ipoguru_api_key'           => '',
			'enable_community_gmp_feed' => '1',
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

	/** Match key for an issue name: case, punctuation, "Limited"/"Ltd"/"IPO"/"SME" removed. */
	public static function match_key( $name ) {
		$s = strtolower( (string) $name );
		$s = preg_replace( '/\b(limited|ltd|ipo|private|pvt|the|sme)\b/', ' ', $s );
		return trim( preg_replace( '/[^a-z0-9]+/', ' ', $s ) );
	}

	/**
	 * GMP and lot size published inside the site bundle (api.ipobulletin.com), indexed by match_key().
	 * The bundle carries GMP for the open issues, but the snapshot only ever looked at the IPO Guru /
	 * ipoalerts symbol maps, so an issue without a symbol showed "n/a".
	 */
	public static function get_bundle_index() {
		$cached = get_transient( 'ipob_bundle_index' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$bundle = self::get_site_bundle();
		$index  = array( 'gmp' => array(), 'lot' => array() );

		$gmp_rows = isset( $bundle['gmp'] ) && is_array( $bundle['gmp'] ) ? $bundle['gmp'] : array();
		foreach ( $gmp_rows as $row ) {
			$key = self::match_key( isset( $row['ipo_name'] ) ? $row['ipo_name'] : '' );
			if ( ! $key ) continue;
			if ( isset( $row['gmp'] ) && null !== $row['gmp'] && '' !== $row['gmp'] ) {
				$index['gmp'][ $key ] = array(
					'gmp'     => $row['gmp'],
					'percent' => isset( $row['gmp_pct'] ) ? $row['gmp_pct'] : null,
					'updated' => isset( $row['last_updated'] ) ? $row['last_updated'] : null,
					'source'  => 'IPO Bulletin API (unofficial grey-market consensus)',
				);
			}
			if ( ! empty( $row['lot_size'] ) ) {
				$index['lot'][ $key ] = (int) $row['lot_size'];
			}
		}

		foreach ( array( 'upcoming', 'allotment' ) as $section ) {
			$rows = isset( $bundle[ $section ] ) && is_array( $bundle[ $section ] ) ? $bundle[ $section ] : array();
			foreach ( $rows as $row ) {
				$key = self::match_key( isset( $row['ipo_name'] ) ? $row['ipo_name'] : '' );
				if ( $key && ! empty( $row['lot_size'] ) && empty( $index['lot'][ $key ] ) ) {
					$index['lot'][ $key ] = (int) $row['lot_size'];
				}
			}
		}

		set_transient( 'ipob_bundle_index', $index, IPOB_GMP_CACHE_TTL );
		return $index;
	}

	/** First usable lot size from a list of candidates (positive int), else null. */
	public static function pick_lot( $candidates ) {
		foreach ( (array) $candidates as $c ) {
			if ( null === $c || '' === $c ) continue;
			$n = (int) $c;
			if ( $n > 0 ) return $n;
		}
		return null;
	}

	/** Fetch official site-bundle from api.ipobulletin.com with robust 429 stale fallback. */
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

	/** Free NSE+BSE official-facts feed (github.com/krupashree1996/ipo-exchange-scrape) */
	public static function get_exchange_scrape_feed() {
		$cached = get_transient( 'ipob_exchange_scrape_feed' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$response = wp_remote_get(
			'https://raw.githubusercontent.com/krupashree1996/ipo-exchange-scrape/main/data/ipos.json',
			array( 'timeout' => 12 )
		);

		if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) {
			$stale = get_transient( 'ipob_exchange_scrape_feed_stale' );
			return is_array( $stale ) ? $stale : array();
		}

		$body = json_decode( wp_remote_retrieve_body( $response ), true );
		$rows = ( is_array( $body ) && isset( $body['ipos'] ) ) ? $body['ipos'] : array();

		$normalized = array();
		foreach ( $rows as $row ) {
			$band   = isset( $row['priceBand'] ) && is_array( $row['priceBand'] ) ? $row['priceBand'] : array();
			$sub    = isset( $row['subscription'] ) && is_array( $row['subscription'] ) ? $row['subscription'] : array();
			$series = isset( $row['series'] ) ? strtoupper( (string) $row['series'] ) : '';
			$normalized[] = array(
				'name'         => isset( $row['companyName'] ) ? $row['companyName'] : 'Unnamed IPO',
				'symbol'       => isset( $row['symbol'] ) ? strtoupper( (string) $row['symbol'] ) : '',
				'board'        => ( 'SME' === $series ) ? 'sme' : 'mainboard',
				'status'       => isset( $row['status'] ) ? $row['status'] : '',
				'open_date'    => isset( $row['issueStartDate'] ) ? $row['issueStartDate'] : '',
				'close_date'   => isset( $row['issueEndDate'] ) ? $row['issueEndDate'] : '',
				'listing_date' => isset( $row['listingDate'] ) ? $row['listingDate'] : '',
				'price_band'   => ( isset( $band['min'] ) && isset( $band['max'] ) ) ? ( $band['min'] . '-' . $band['max'] ) : '',
				'issue_price'  => isset( $row['issuePrice'] ) ? $row['issuePrice'] : null,
				'lot_size'     => isset( $row['lotSize'] ) ? $row['lotSize'] : '',
				'issue_size'   => isset( $row['issueSize']['amount'] ) ? $row['issueSize']['amount'] : '',
				'subscription'  => isset( $sub['timesSubscribed'] ) ? $sub['timesSubscribed'] : null,
				'listing_price' => isset( $row['listingPrice'] ) ? $row['listingPrice'] : ( isset( $row['closePrice'] ) ? $row['closePrice'] : null ),
				'gain_pct'      => isset( $row['gainPct'] ) ? $row['gainPct'] : ( isset( $row['gainedPercentage'] ) ? $row['gainedPercentage'] : null ),
			);
		}

		set_transient( 'ipob_exchange_scrape_feed', $normalized, HOUR_IN_SECONDS );
		set_transient( 'ipob_exchange_scrape_feed_stale', $normalized, WEEK_IN_SECONDS );
		return $normalized;
	}

	/** Free NSE+BSE facts + InvestorGain GMP feed (github.com/awesome-et/IPOFetch) */
	public static function get_investorgain_gmp_feed() {
		$cached = get_transient( 'ipob_investorgain_feed' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$response = wp_remote_get(
			'https://raw.githubusercontent.com/awesome-et/IPOFetch/main/data/ipos.json',
			array( 'timeout' => 12 )
		);

		if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) {
			$stale = get_transient( 'ipob_investorgain_feed_stale' );
			return is_array( $stale ) ? $stale : array();
		}

		$body = json_decode( wp_remote_retrieve_body( $response ), true );
		$rows = ( is_array( $body ) && isset( $body['ipos'] ) ) ? $body['ipos'] : array();

		$normalized = array();
		foreach ( $rows as $row ) {
			$band = isset( $row['priceBand'] ) && is_array( $row['priceBand'] ) ? $row['priceBand'] : array();
			$gmp  = isset( $row['gmp'] ) && is_array( $row['gmp'] ) ? $row['gmp'] : null;
			$normalized[] = array(
				'name'         => isset( $row['companyName'] ) ? $row['companyName'] : 'Unnamed IPO',
				'board'        => ( isset( $row['platform'] ) && 'SME' === strtoupper( $row['platform'] ) ) ? 'sme' : 'mainboard',
				'status'       => isset( $row['status'] ) ? $row['status'] : '',
				'open_date'    => isset( $row['openDate'] ) ? $row['openDate'] : '',
				'close_date'   => isset( $row['closeDate'] ) ? $row['closeDate'] : '',
				'listing_date' => isset( $row['listingDate'] ) ? $row['listingDate'] : '',
				'price_band'   => ( isset( $band['min'] ) && isset( $band['max'] ) ) ? ( $band['min'] . '-' . $band['max'] ) : '',
				'lot_size'     => isset( $row['lotSize'] ) ? $row['lotSize'] : '',
				'issue_size'   => isset( $row['issueSize'] ) ? $row['issueSize'] : '',
				'gmp'          => $gmp && isset( $gmp['value'] ) ? $gmp['value'] : null,
				'gmp_percent'  => $gmp && isset( $gmp['percent'] ) ? $gmp['percent'] : null,
				'gmp_source'   => 'InvestorGain (unofficial grey-market tracker)',
				'subscription' => isset( $row['subscriptionTimes'] ) ? $row['subscriptionTimes'] : null,
			);
		}

		set_transient( 'ipob_investorgain_feed', $normalized, HOUR_IN_SECONDS );
		set_transient( 'ipob_investorgain_feed_stale', $normalized, WEEK_IN_SECONDS );
		return $normalized;
	}

	/** Secondary GMP reading from ipoalerts.in. */
	public static function get_gmp_data_secondary() {
		$cached = get_transient( 'ipob_gmp_data_secondary' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$response = wp_remote_get( 'https://api.ipoalerts.in/ipos?status=open,upcoming&includeGmp=true', array(
			'timeout' => 12,
		) );

		if ( is_wp_error( $response ) || wp_remote_retrieve_response_code( $response ) !== 200 ) {
			$stale = get_transient( 'ipob_gmp_data_secondary_stale' );
			return is_array( $stale ) ? $stale : array();
		}

		$body = json_decode( wp_remote_retrieve_body( $response ), true );
		$rows = ( is_array( $body ) && isset( $body['ipos'] ) ) ? $body['ipos'] : array();

		$data = array();
		foreach ( $rows as $row ) {
			if ( ! empty( $row['symbol'] ) && ! empty( $row['gmp'] ) && is_array( $row['gmp'] ) ) {
				$data[] = array(
					'symbol'     => $row['symbol'],
					'gmp'        => $row['gmp']['value'] ?? ( $row['gmp']['gmp'] ?? null ),
					'gmpPercent' => $row['gmp']['percent'] ?? ( $row['gmp']['gmpPercent'] ?? null ),
					'updated_at' => $row['gmp']['updatedAt'] ?? null,
				);
			}
		}

		set_transient( 'ipob_gmp_data_secondary', $data, IPOB_GMP_CACHE_TTL );
		set_transient( 'ipob_gmp_data_secondary_stale', $data, WEEK_IN_SECONDS );
		return $data;
	}

	/** Core IPO calendar data (status = open | upcoming | listed). */
	public static function get_calendar_data( $status = 'open' ) {
		$transient_key = 'ipob_calendar_' . sanitize_key( $status );
		$cached = get_transient( $transient_key );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$response = wp_remote_get( 'https://api.ipoalerts.in/ipos?status=' . rawurlencode( $status ), array(
			'timeout' => 12,
		) );

		$data = array();
		if ( ! is_wp_error( $response ) && wp_remote_retrieve_response_code( $response ) === 200 ) {
			$body = json_decode( wp_remote_retrieve_body( $response ), true );
			$data = ( is_array( $body ) && isset( $body['ipos'] ) ) ? $body['ipos'] : array();
		} else {
			$stale = get_transient( $transient_key . '_stale' );
			if ( is_array( $stale ) ) {
				$data = $stale;
			}
		}

		/** Fold in the official exchange scrape feed for listed and closed issues.
		 * Listed: recent listings (listing_date < 90 days), requires issue price + symbol.
		 * Closed: recently closed issues (close_date < 60 days), needs close_date + symbol.
		 */
		if ( in_array( $status, array( 'listed', 'closed' ), true ) ) {
			$seen = array();
			foreach ( $data as $ipo ) {
				$n = isset( $ipo['companyName'] ) ? $ipo['companyName'] : ( isset( $ipo['name'] ) ? $ipo['name'] : '' );
				if ( $n ) $seen[ self::normalize_name( $n ) ] = true;
			}
			$cutoff     = 'closed' === $status ? strtotime( '-60 days' ) : strtotime( '-90 days' );
			$date_field = 'closed' === $status ? 'close_date'   : 'listing_date';
			$now        = time();

			foreach ( (array) self::get_exchange_scrape_feed() as $row ) {
				if ( $status !== strtolower( isset( $row['status'] ) ? $row['status'] : '' ) ) continue;
				if ( ! $row[ $date_field ] || ! $row['symbol'] ) continue;
				if ( 'listed' === $status && null === $row['issue_price'] ) continue;

				$ts = strtotime( $row[ $date_field ] );
				if ( ! $ts || $ts < $cutoff || $ts > $now ) continue;

				$key = self::normalize_name( $row['name'] );
				if ( isset( $seen[ $key ] ) ) continue;
				$seen[ $key ] = true;

				$data[] = array(
					'companyName' => $row['name'],
					'symbol'      => $row['symbol'],
					'issuePrice'  => $row['issue_price'],
					'listingDate' => $row['listing_date'],
					'issueSize'   => $row['issue_size'],
					'board'         => $row['board'],
					'listing_price' => $row['listing_price'] ?? null,
					'gain_pct'      => $row['gain_pct'] ?? null,
				);
			}
		}

		set_transient( $transient_key, $data, IPOB_CACHE_TTL );
		set_transient( $transient_key . '_stale', $data, WEEK_IN_SECONDS );
		return $data;
	}

	/** Merged snapshot combining calendar feeds, live GMP, and official exchange data. */
	public static function get_merged_snapshot() {
		$cached = get_transient( 'ipob_merged_snapshot' );
		if ( false !== $cached && is_array( $cached ) ) return $cached;

		$gmp_list  = self::get_gmp_data();
		$gmp_list2 = self::get_gmp_data_secondary();
		$bundle    = self::get_bundle_index();
		$open_list = self::get_calendar_data( 'open' );
		$upcoming  = self::get_calendar_data( 'upcoming' );
		$closed_list = self::get_calendar_data( 'closed' );
		$listed      = self::get_calendar_data( 'listed' );

		$gmp_by_symbol = array();
		foreach ( (array) $gmp_list as $item ) {
			if ( ! empty( $item['symbol'] ) ) {
				$gmp_by_symbol[ strtoupper( $item['symbol'] ) ] = $item;
			}
		}
		$gmp2_by_symbol = array();
		foreach ( (array) $gmp_list2 as $item ) {
			if ( ! empty( $item['symbol'] ) ) {
				$gmp2_by_symbol[ strtoupper( $item['symbol'] ) ] = $item;
			}
		}

		$merged = array();
		$seen_names = array();

		foreach ( array_merge( (array) $open_list, (array) $upcoming, (array) $closed_list, (array) $listed ) as $ipo ) {
			$symbol = strtoupper( isset( $ipo['symbol'] ) ? $ipo['symbol'] : '' );
			$name   = isset( $ipo['companyName'] ) ? $ipo['companyName'] : ( isset( $ipo['name'] ) ? $ipo['name'] : 'Unnamed IPO' );

			$st = strtolower( isset( $ipo['status'] ) ? $ipo['status'] : '' );

			// STRICT HARD FILTER: Exclude already-listed companies from upcoming and open only.
			// (closed/listed issues are already known-listed; do not filter them out.)
			if ( in_array( $st, array( 'open', 'upcoming' ), true ) && self::is_already_listed( $name, $symbol ) ) {
				continue;
			}

			// Cut-off: closed issues within 60 days, listed issues within 90 days.
			if ( 'closed' === $st ) {
				$close_raw = isset( $ipo['closeDate'] ) ? $ipo['closeDate'] : ( isset( $ipo['endDate'] ) ? $ipo['endDate'] : '' );
				$close_ts  = strtotime( (string) $close_raw );
				if ( ! $close_ts || $close_ts < strtotime( '-60 days' ) ) continue;
			}
			if ( 'listed' === $st ) {
				$listing_raw = isset( $ipo['listingDate'] ) ? $ipo['listingDate'] : '';
				$listing_ts  = strtotime( (string) $listing_raw );
				if ( ! $listing_ts || $listing_ts < strtotime( '-90 days' ) ) continue;
			}

			$gmp    = isset( $gmp_by_symbol[ $symbol ] ) ? $gmp_by_symbol[ $symbol ] : null;
			$gmp2   = isset( $gmp2_by_symbol[ $symbol ] ) ? $gmp2_by_symbol[ $symbol ] : null;
			$bkey   = self::match_key( $name );
			$bgmp   = isset( $bundle['gmp'][ $bkey ] ) ? $bundle['gmp'][ $bkey ] : null;   // name match: no symbol needed
			$lot    = self::pick_lot( array(
				isset( $ipo['minQty'] ) ? $ipo['minQty'] : null,          // ipoalerts sends the lot as minQty
				isset( $ipo['lotSize'] ) ? $ipo['lotSize'] : null,
				isset( $bundle['lot'][ $bkey ] ) ? $bundle['lot'][ $bkey ] : null,
			) );
			$type   = strtoupper( isset( $ipo['type'] ) ? $ipo['type'] : 'EQ' );
			$seen_names[ self::normalize_name( $name ) ] = true;

			$merged[] = array(
				'name'         => $name,
				'symbol'       => $symbol,
				'slug'         => isset( $ipo['slug'] ) ? $ipo['slug'] : sanitize_title( $symbol ?: $name ),
				'board'        => ( 'SME' === $type ) ? 'sme' : 'mainboard',
				'status'       => isset( $ipo['status'] ) ? $ipo['status'] : '',
				'price_band'   => isset( $ipo['priceRange'] ) ? $ipo['priceRange'] : ( isset( $ipo['priceBand'] ) ? $ipo['priceBand'] : '' ),
				'issue_size'   => isset( $ipo['issueSize'] ) ? $ipo['issueSize'] : '',
				'open_date'    => isset( $ipo['openDate'] ) ? $ipo['openDate'] : ( isset( $ipo['startDate'] ) ? $ipo['startDate'] : '' ),
				'close_date'   => isset( $ipo['closeDate'] ) ? $ipo['closeDate'] : ( isset( $ipo['endDate'] ) ? $ipo['endDate'] : '' ),
				'listing_date' => isset( $ipo['listingDate'] ) ? $ipo['listingDate'] : '',
				'lot_size'     => $lot,
				'gmp'          => $gmp && isset( $gmp['gmp'] ) ? $gmp['gmp'] : ( $bgmp ? $bgmp['gmp'] : null ),
				'gmp_percent'  => $gmp && isset( $gmp['gmpPercent'] ) ? $gmp['gmpPercent'] : ( $bgmp ? $bgmp['percent'] : null ),
				'gmp_source'   => $gmp ? 'IPO Guru' : ( $bgmp ? $bgmp['source'] : null ),
				'gmp_updated'  => $gmp && isset( $gmp['gmp_updated_at'] ) ? $gmp['gmp_updated_at'] : ( $gmp && isset( $gmp['updated_at'] ) ? $gmp['updated_at'] : ( $bgmp ? $bgmp['updated'] : null ) ),
				'gmp2'         => $gmp2 && $gmp2['gmp'] !== null ? $gmp2['gmp'] : null,
				'gmp2_percent' => $gmp2 && $gmp2['gmpPercent'] !== null ? $gmp2['gmpPercent'] : null,
				'gmp2_source'  => ( $gmp2 && $gmp2['gmp'] !== null ) ? 'ipoalerts.in' : null,
				'gmp2_updated' => $gmp2 && ! empty( $gmp2['updated_at'] ) ? $gmp2['updated_at'] : null,
				'subscription' => $gmp && isset( $gmp['subscription'] ) ? $gmp['subscription'] : null,
			);
		}

		// Fold in InvestorGain community GMP feed
		$settings = self::settings();
		if ( ! empty( $settings['enable_community_gmp_feed'] ) ) {
			foreach ( (array) self::get_investorgain_gmp_feed() as $exp ) {
				$ig_st = strtolower( $exp['status'] );
				if ( 'closed' === $ig_st ) {
					$ig_close_ts = strtotime( $exp['close_date'] ?? '' );
					if ( ! $ig_close_ts || $ig_close_ts < strtotime( '-60 days' ) ) continue;
				}
				if ( 'listed' === $ig_st ) {
					$ig_list_ts = strtotime( $exp['listing_date'] ?? '' );
					if ( ! $ig_list_ts || $ig_list_ts < strtotime( '-90 days' ) ) continue;
				}
				if ( ! in_array( $ig_st, array( 'open', 'upcoming', 'closed', 'listed' ), true ) ) continue;
				$key = self::normalize_name( $exp['name'] );
				if ( isset( $seen_names[ $key ] ) ) continue;

				if ( self::is_already_listed( $exp['name'] ) ) continue;

				$seen_names[ $key ] = true;
				$merged[] = array(
					'name'         => $exp['name'],
					'symbol'       => '',
					'slug'         => sanitize_title( $exp['name'] ),
					'board'        => $exp['board'],
					'status'       => $exp['status'],
					'price_band'   => $exp['price_band'],
					'issue_size'   => $exp['issue_size'],
					'open_date'    => $exp['open_date'],
					'close_date'   => $exp['close_date'],
					'listing_date' => $exp['listing_date'],
					'lot_size'     => self::pick_lot( array( $exp['lot_size'], isset( $bundle['lot'][ $key ] ) ? $bundle['lot'][ $key ] : null ) ),
					'gmp'          => $exp['gmp'],
					'gmp_percent'  => $exp['gmp_percent'],
					'gmp_source'   => $exp['gmp'] !== null ? $exp['gmp_source'] : null,
					'gmp_updated'  => null,
					'gmp2'         => null,
					'gmp2_percent' => null,
					'gmp2_source'  => null,
					'gmp2_updated' => null,
					'subscription' => $exp['subscription'],
				);
			}
		}

		// Fold in NSE+BSE official facts feed
		foreach ( (array) self::get_exchange_scrape_feed() as $row ) {
			$key = self::normalize_name( $row['name'] );
			if ( isset( $seen_names[ $key ] ) ) {
				if ( ! empty( $row['subscription'] ) ) {
					foreach ( $merged as &$m_row ) {
						if ( self::normalize_name( $m_row['name'] ) === $key ) {
							if ( empty( $m_row['subscription'] ) || $m_row['subscription'] === '—' ) {
								$m_row['subscription'] = $row['subscription'];
							}
							break;
						}
					}
					unset( $m_row );
				}
				continue;
			}
			$st = strtolower( $row['status'] );
			if ( 'closed' === $st ) {
				$close_ts = strtotime( $row['close_date'] ?? '' );
				if ( ! $close_ts || $close_ts < strtotime( '-60 days' ) ) continue;
			}
			if ( 'listed' === $st ) {
				$listing_ts = strtotime( $row['listing_date'] ?? '' );
				if ( ! $listing_ts || $listing_ts < strtotime( '-90 days' ) ) continue;
			}
			if ( ! in_array( $st, array( 'open', 'upcoming', 'closed', 'listed' ), true ) ) continue;
			if ( in_array( $st, array( 'open', 'upcoming' ), true ) && self::is_already_listed( $row['name'], $row['symbol'] ) ) continue;

			$seen_names[ $key ] = true;
			$merged[] = array(
				'name'         => $row['name'],
				'symbol'       => $row['symbol'],
				'slug'         => sanitize_title( $row['name'] ),
				'board'        => $row['board'],
				'status'       => $row['status'],
				'price_band'   => $row['price_band'],
				'issue_size'   => $row['issue_size'],
				'open_date'    => $row['open_date'],
				'close_date'   => $row['close_date'],
				'listing_date' => $row['listing_date'],
				'lot_size'     => self::pick_lot( array( $row['lot_size'], isset( $bundle['lot'][ $key ] ) ? $bundle['lot'][ $key ] : null ) ),
				'issue_price'  => isset( $row['issue_price'] ) ? $row['issue_price'] : null,
				'listing_price'=> isset( $row['listing_price'] ) ? $row['listing_price'] : null,
				'gain_pct'     => isset( $row['gain_pct'] ) ? $row['gain_pct'] : null,
				'gmp'          => isset( $bundle['gmp'][ $key ] ) ? $bundle['gmp'][ $key ]['gmp'] : null,
				'gmp_percent'  => isset( $bundle['gmp'][ $key ] ) ? $bundle['gmp'][ $key ]['percent'] : null,
				'gmp_source'   => isset( $bundle['gmp'][ $key ] ) ? $bundle['gmp'][ $key ]['source'] : null,
				'gmp_updated'  => isset( $bundle['gmp'][ $key ] ) ? $bundle['gmp'][ $key ]['updated'] : null,
				'gmp2'         => null,
				'gmp2_percent' => null,
				'gmp2_source'  => null,
				'gmp2_updated' => null,
				'subscription' => $row['subscription'],
			);
		}

		// 4.0.9: the pushed IPO Guru data (GMP, update time, subscription, dates, issue size).
		// Priority: dates/price/lot from the official & exchange feeds, GMP and subscription from IPO Guru,
		// and only when neither has a value does the card say "To be announced".
		if ( function_exists( 'ipob_ipoguru_row' ) ) {
			foreach ( $merged as &$mrow ) {
				$push = ipob_ipoguru_row( $mrow['name'] ?? '' );
				if ( ! $push ) {
					continue;
				}
				// Part 0b: field-level merge - an empty placeholder never masks a filled value, and a GMP of 0
				// with a fresh timestamp counts as a real quote.
				$mrow = ipob_merge_fields( $mrow, $push, array(
					'open_date', 'close_date', 'allotment_date', 'listing_date', 'issue_size', 'price_band',
					'lot_size', 'subscription', 'gmp', 'gmp_updated', 'board', 'status', 'source', 'sources_n',
				) );
				foreach ( array( 'open_date', 'close_date', 'allotment_date', 'listing_date', 'issue_size', 'price_band' ) as $f ) {
					if ( empty( $mrow[ $f ] ) && ! empty( $push[ $f ] ) ) {
						$mrow[ $f ] = $push[ $f ];
					}
				}
				if ( empty( $mrow['lot_size'] ) && ! empty( $push['lot_size'] ) ) {
					$mrow['lot_size'] = (int) $push['lot_size'];
				}
				if ( ( ! isset( $mrow['gmp'] ) || null === $mrow['gmp'] || '' === $mrow['gmp'] ) && isset( $push['gmp'] ) && null !== $push['gmp'] && '' !== $push['gmp'] ) {
					$mrow['gmp']         = $push['gmp'];
					$mrow['gmp_source']  = 'IPO Guru';
					$mrow['gmp_updated'] = $push['gmp_updated'] ?? '';
					$mrow['gmp_percent'] = $push['gmp_percent'] ?? null;
				}
				if ( empty( $mrow['subscription'] ) && isset( $push['subscription'] ) && null !== $push['subscription'] ) {
					$mrow['subscription'] = $push['subscription'];
				}
			}
			unset( $mrow );
		}

		set_transient( 'ipob_merged_snapshot', $merged, IPOB_CACHE_TTL );
		set_transient( 'ipob_merged_snapshot_stale', $merged, WEEK_IN_SECONDS );
		return $merged;
	}

	/** Helper for v4 templates: returns array of upcoming IPOs */
	public static function get_upcoming_ipos( $limit = 50 ) {
		$snapshot = self::get_merged_snapshot();
		$today = current_time( 'Y-m-d' );
		$upcoming = array_values( array_filter( (array) $snapshot, function( $r ) use ( $today ) {
			$st = strtolower( $r['status'] ?? '' );
			if ( 'open' === $st || 'closed' === $st || 'listed' === $st ) {
				return false;
			}
			if ( ! empty( $r['open_date'] ) && $r['open_date'] <= $today ) {
				return false;
			}
			return 'upcoming' === $st;
		} ) );

		$formatted = array();
		foreach ( array_slice( $upcoming, 0, $limit ) as $u ) {
			$low  = isset( $u['price_band_low'] ) ? $u['price_band_low'] : '';
			$high = isset( $u['price_band_high'] ) ? $u['price_band_high'] : '';
			$band = $u['price_band'] ?: ( ( $low && $high ) ? "₹$low–₹$high" : ( $high ? "₹$high" : '—' ) );

			$gmp_str = '—';
			if ( isset( $u['gmp'] ) && $u['gmp'] !== null && $u['gmp'] !== '' && '—' !== $u['gmp'] ) {
				$gmp_str = '₹' . $u['gmp'];
				if ( isset( $u['gmp_percent'] ) && $u['gmp_percent'] !== null ) {
					$gmp_str .= ' (' . $u['gmp_percent'] . '%)';
				}
			}

			$dates = 'TBA';
			if ( ! empty( $u['open_date'] ) ) {
				$dates = function_exists( 'ipob_format_date_range' ) ?
				         ipob_format_date_range( $u['open_date'], $u['close_date'] ?? '' ) :
				         $u['open_date'];
			}

			$formatted[] = array(
				'name'        => $u['name'],
				'board'       => ucfirst( $u['board'] ?? 'mainboard' ),
				'dates'       => $dates,
				'price_band'  => $band,
				'size'        => ! empty( $u['issue_size'] ) ? ( function_exists( 'ipob_format_crore' ) ? ipob_format_crore( $u['issue_size'] ) : ( is_numeric( $u['issue_size'] ) ? ( '₹' . $u['issue_size'] . ' Cr' ) : $u['issue_size'] ) ) : '—',
				'gmp'         => $gmp_str,
				'slug'        => $u['slug'] ?? sanitize_title( $u['name'] ),
			);
		}
		foreach ( $formatted as &$frow ) {
			$frow['hub_url']      = function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $frow['name'] ?? '' ) : '';
			$frow['status_label'] = function_exists( 'ipob_status_label' ) ? ipob_status_label( $frow ) : '';
		}
		unset( $frow );

		return $formatted;
	}

	/** Board label for a card: SME or Mainboard, never 'Sme'. */
	public static function board_label( $board ) {
		return 'sme' === strtolower( (string) $board ) ? 'SME' : 'Mainboard';
	}

	/** Helper for v4 templates: returns array of open IPOs */
	public static function get_open_ipos() {
		$snapshot = self::get_merged_snapshot();
		$open = array_values( array_filter( (array) $snapshot, function( $r ) {
			return strtolower( $r['status'] ?? '' ) === 'open';
		} ) );

		$formatted = array();
		foreach ( $open as $o ) {
			$gmp_str = 'To be announced';
			if ( isset( $o['gmp'] ) && $o['gmp'] !== null && $o['gmp'] !== '' && '—' !== $o['gmp'] ) {
				$gmp_str = '₹' . $o['gmp'];
			}

			$sub_str = '—';
			if ( isset( $o['subscription'] ) && $o['subscription'] !== null && $o['subscription'] !== '' && '—' !== $o['subscription'] ) {
				$sub_str = function_exists( 'ipob_format_subscription' ) ?
				           ipob_format_subscription( $o['subscription'] ) :
				           ( $o['subscription'] . 'x' );
			}

			$formatted[] = array(
				'name'         => $o['name'],
				'board'        => self::board_label( $o['board'] ?? 'mainboard' ),
				'price_band'   => $o['price_band'] ?: '—',
				'lot_size'     => $o['lot_size'] ?? '—',
				'subscription' => $sub_str,
				'gmp'          => $gmp_str,
				'close_date'   => ! empty( $o['close_date'] ) ? date( 'j M', strtotime( $o['close_date'] ) ) : 'TBA',
				'slug'         => $o['slug'] ?? sanitize_title( $o['name'] ),
			);
		}
		foreach ( $formatted as &$frow ) {
			$frow['hub_url']      = function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $frow['name'] ?? '' ) : '';
			$frow['status_label'] = function_exists( 'ipob_status_label' ) ? ipob_status_label( $frow ) : '';
		}
		unset( $frow );

		return $formatted;
	}

	/** Helper for v4 templates: returns array of recently listed IPOs */
	public static function get_listed_ipos( $limit = 60 ) {
		$listed = self::get_calendar_data( 'listed' );

		// Sort by listing date descending (newest first).
		usort( $listed, function ( $a, $b ) {
			$da = strtotime( $a['listingDate'] ?? $a['listing_date'] ?? '' );
			$db = strtotime( $b['listingDate'] ?? $b['listing_date'] ?? '' );
			if ( ! $da && ! $db ) return 0;
			if ( ! $da ) return 1;
			if ( ! $db ) return -1;
			return $db <=> $da;
		} );

		$formatted = array();

		foreach ( array_slice( (array) $listed, 0, $limit ) as $l ) {
			$name = $l['companyName'] ?? ( $l['name'] ?? '' );
			$sym  = $l['symbol'] ?? '';
			$issue_price = $l['issuePrice'] ?? null;
			$perf = function_exists( 'ipob_get_ipo_performance' ) && $sym ?
			        ipob_get_ipo_performance( $sym, $issue_price ) : null;

			$gain_str = '—';
			$listing_price = '—';
			if ( $perf && $perf['listing_gain'] !== null ) {
				$gain_str = ( $perf['listing_gain'] >= 0 ? '+' : '' ) . number_format( $perf['listing_gain'], 2 ) . '%';
				$listing_price = $perf['ltp'] ? number_format( $perf['ltp'], 2 ) : '—';
			} elseif ( ! empty( $l['listing_price'] ) || ! empty( $l['gain_pct'] ) ) {
				if ( ! empty( $l['listing_price'] ) ) {
					$listing_price = number_format( (float) $l['listing_price'], 2 );
				}
				if ( ! empty( $l['gain_pct'] ) ) {
					$gain_str = ( $l['gain_pct'] >= 0 ? '+' : '' ) . number_format( (float) $l['gain_pct'], 2 ) . '%';
				} elseif ( $issue_price && (float) $issue_price > 0 && ! empty( $l['listing_price'] ) ) {
					$gain = ( ( (float) $l['listing_price'] - (float) $issue_price ) / (float) $issue_price ) * 100;
					$gain_str = ( $gain >= 0 ? '+' : '' ) . number_format( $gain, 2 ) . '%';
				}
			}

			$formatted[] = array(
				'name'          => $name,
				'listing_date'  => $l['listingDate'] ?? ( $l['listing_date'] ?? '' ),
				'issue_price'   => $issue_price ? number_format( (float) $issue_price, 2 ) : '—',
				'listing_price' => $listing_price,
				'gain_pct'      => $gain_str,
				'board'         => ucfirst( $l['board'] ?? 'mainboard' ),
				'symbol'        => $sym,
			);
		}
		foreach ( $formatted as &$frow ) {
			$frow['hub_url']      = function_exists( 'ipob_hub_url' ) ? ipob_hub_url( $frow['name'] ?? '' ) : '';
			$frow['status_label'] = function_exists( 'ipob_status_label' ) ? ipob_status_label( $frow ) : '';
		}
		unset( $frow );

		return $formatted;
	}

	/** Lowercase alphanumeric helper. */
	public static function normalize_name( $name ) {
		return preg_replace( '/[^a-z0-9]/', '', strtolower( (string) $name ) );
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

