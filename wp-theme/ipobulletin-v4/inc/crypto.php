<?php
/**
 * IPO Bulletin — crypto quotes (free, via the same Yahoo Finance technique
 * used for stocks and indices elsewhere in this theme — Yahoo lists major
 * crypto pairs as regular tickers, e.g. BTC-USD, ETH-USD).
 */

if ( ! defined( 'ABSPATH' ) ) exit;

/** Top coins shown in the sidebar + dedicated Crypto page. Cached 10 min. */
function ipob_get_crypto_quotes() {
	$cached = get_transient( 'ipob_crypto_quotes' );
	if ( false !== $cached ) return $cached;

	$coins = array(
		'Bitcoin'    => 'BTC-USD',
		'Ethereum'   => 'ETH-USD',
		'BNB'        => 'BNB-USD',
		'Solana'     => 'SOL-USD',
		'XRP'        => 'XRP-USD',
		'Dogecoin'   => 'DOGE-USD',
		'Cardano'    => 'ADA-USD',
		'Tron'       => 'TRX-USD',
		'Polkadot'   => 'DOT-USD',
		'Litecoin'   => 'LTC-USD',
	);

	$out = array();
	foreach ( $coins as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	if ( ! empty( $out ) ) {
		set_transient( 'ipob_crypto_quotes', $out, 12 * 12 * HOUR_IN_SECONDS );
		set_transient( 'ipob_crypto_quotes_stale', $out, DAY_IN_SECONDS );
		return $out;
	}
	$stale = get_transient( 'ipob_crypto_quotes_stale' );
	return $stale ? $stale : array();
}

/** Expanded set (~25) of real coins for the dedicated /cryptocurrencies/ page — same Yahoo source, bigger basket. */
function ipob_get_all_crypto_quotes() {
	$cached = get_transient( 'ipob_crypto_quotes_full' );
	if ( false !== $cached ) return $cached;

	$coins = array(
		'Bitcoin'      => 'BTC-USD',
		'Ethereum'     => 'ETH-USD',
		'BNB'          => 'BNB-USD',
		'Solana'       => 'SOL-USD',
		'XRP'          => 'XRP-USD',
		'Dogecoin'     => 'DOGE-USD',
		'Cardano'      => 'ADA-USD',
		'Tron'         => 'TRX-USD',
		'Polkadot'     => 'DOT-USD',
		'Litecoin'     => 'LTC-USD',
		'Chainlink'    => 'LINK-USD',
		'Avalanche'    => 'AVAX-USD',
		'Shiba Inu'    => 'SHIB-USD',
		'Polygon'      => 'MATIC-USD',
		'Bitcoin Cash' => 'BCH-USD',
		'Stellar'      => 'XLM-USD',
		'Uniswap'      => 'UNI-USD',
		'Monero'       => 'XMR-USD',
		'Ethereum Classic' => 'ETC-USD',
		'Filecoin'     => 'FIL-USD',
		'Aptos'        => 'APT-USD',
		'Cosmos'       => 'ATOM-USD',
		'Near Protocol' => 'NEAR-USD',
		'Internet Computer' => 'ICP-USD',
		'Hedera'       => 'HBAR-USD',
	);

	$out = array();
	foreach ( $coins as $label => $symbol ) {
		$q = ipob_fetch_yahoo_quote( $symbol );
		if ( $q ) $out[ $label ] = $q;
	}

	if ( ! empty( $out ) ) {
		set_transient( 'ipob_crypto_quotes_full', $out, 12 * 12 * HOUR_IN_SECONDS );
		set_transient( 'ipob_crypto_quotes_full_stale', $out, DAY_IN_SECONDS );
		return $out;
	}
	$stale = get_transient( 'ipob_crypto_quotes_full_stale' );
	return $stale ? $stale : array();
}
