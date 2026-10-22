<?php
if ( ! defined( 'ABSPATH' ) ) exit;
$market = ipob_get_live_market_status();
?>
<!DOCTYPE html>
<html <?php language_attributes(); ?> data-theme="light">
<head>
	<meta charset="<?php bloginfo( 'charset' ); ?>">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<link rel="icon" type="image/webp" href="<?php echo esc_url( get_template_directory_uri() . '/assets/logo-icon.webp' ); ?>">
	<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>

<!-- TICKER STRIP -->
<div class="ticker-bar">
	<div class="ticker-inner">
		<span class="ticker-timestamp" id="ipob-ticker-clock" title="Current Indian Standard Time (IST)">
			<span class="pulse-dot" style="background:#10B981;"></span>
			<span class="ticker-clock-time" data-ist-clock><?php echo esc_html( function_exists( 'ipob_get_current_ist_time' ) ? ipob_get_current_ist_time() : ( wp_date( 'j M Y, H:i', current_time( 'timestamp' ), new DateTimeZone( 'Asia/Kolkata' ) ) . ' IST' ) ); ?></span>
		</span>
		<script>
		(function(){
			try {
				var el = document.querySelector('[data-ist-clock]');
				if (el) {
					var d = new Date();
					var f = new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
					el.textContent = f.format(d) + ' IST';
				}
			} catch(e){}
		})();
		</script>
		<span class="ticker-source-tag" title="Market Data Attribution">
			<span class="ticker-source-label">Source:</span> <?php echo esc_html( $market['source'] ?? 'Yahoo Finance via IPO Bulletin API' ); ?>
		</span>
		<div class="ticker-item" data-tooltip="NIFTY 50 as of <?php echo esc_attr( $market['nifty_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['nifty_source'] ?? $market['source'] ); ?>)" title="NIFTY 50 as of <?php echo esc_attr( $market['nifty_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['nifty_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">NIFTY 50</span>
			<span class="ticker-val tnum"><?php echo esc_html( $market['nifty50'] ?? '—' ); ?></span>
			<?php if ( ! empty( $market['nifty_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="BANK NIFTY as of <?php echo esc_attr( $market['banknifty_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['banknifty_source'] ?? $market['source'] ); ?>)" title="BANK NIFTY as of <?php echo esc_attr( $market['banknifty_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['banknifty_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">BANK NIFTY</span>
			<span class="ticker-val tnum"><?php echo esc_html( $market['banknifty'] ?? '—' ); ?></span>
			<?php if ( ! empty( $market['banknifty_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['banknifty_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['banknifty_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="SENSEX as of <?php echo esc_attr( $market['sensex_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['sensex_source'] ?? $market['source'] ); ?>)" title="SENSEX as of <?php echo esc_attr( $market['sensex_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['sensex_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">SENSEX</span>
			<span class="ticker-val tnum"><?php echo esc_html( $market['sensex'] ?? '—' ); ?></span>
			<?php if ( ! empty( $market['sensex_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="INDIA VIX as of <?php echo esc_attr( $market['vix_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['vix_source'] ?? $market['source'] ); ?>)" title="INDIA VIX as of <?php echo esc_attr( $market['vix_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['vix_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">INDIA VIX</span>
			<span class="ticker-val tnum"><?php echo esc_html( $market['vix'] ?? '—' ); ?></span>
			<?php if ( ! empty( $market['vix_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['vix_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['vix_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="Gold (COMEX futures, USD/oz) as of <?php echo esc_attr( $market['gold_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['gold_source'] ?? $market['source'] ); ?>)" title="Gold (COMEX futures, USD/oz) as of <?php echo esc_attr( $market['gold_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['gold_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">Gold (COMEX futures, USD/oz)</span>
			<span class="ticker-val tnum"><?php echo ( '—' !== ( $market['gold'] ?? '—' ) ) ? ( '$' . esc_html( $market['gold'] ) ) : '—'; ?></span>
			<?php if ( ! empty( $market['gold_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['gold_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['gold_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="Brent (futures, USD/bbl) as of <?php echo esc_attr( $market['crude_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['crude_source'] ?? $market['source'] ); ?>)" title="Brent (futures, USD/bbl) as of <?php echo esc_attr( $market['crude_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['crude_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">Brent (futures, USD/bbl)</span>
			<span class="ticker-val tnum"><?php echo ( '—' !== ( $market['crude'] ?? '—' ) ) ? ( '$' . esc_html( $market['crude'] ) ) : '—'; ?></span>
			<?php if ( ! empty( $market['crude_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['crude_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['crude_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="USD / INR rate as of <?php echo esc_attr( $market['usdinr_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['usdinr_source'] ?? $market['source'] ); ?>)" title="USD / INR rate as of <?php echo esc_attr( $market['usdinr_asof'] ?? $market['timestamp'] ); ?> (Source: <?php echo esc_attr( $market['usdinr_source'] ?? $market['source'] ); ?>)">
			<span class="ticker-label">USD / INR</span>
			<span class="ticker-val tnum"><?php echo ( '—' !== ( $market['usdinr'] ?? '—' ) ) ? ( '₹' . esc_html( $market['usdinr'] ) ) : '—'; ?></span>
		</div>
	</div>
</div>

<!-- SITE HEADER -->
<header class="site-header">
	<div class="container">
		<div class="header-main">
			<div class="brand-group">
				<a href="<?php echo esc_url( home_url( '/' ) ); ?>" style="display:flex; align-items:center; gap:10px; text-decoration:none;">
					<img src="<?php echo esc_url( get_template_directory_uri() . '/assets/logo-icon.webp' ); ?>" alt="IPO Bulletin" width="36" height="36" style="border-radius:6px; object-fit:contain; flex-shrink:0;" loading="eager">
					<span class="logo-text">IPO<span class="logo-accent">Bulletin</span></span>
				</a>
			</div>

			<nav class="header-nav">
				<div class="nav-dropdown-wrap">
					<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="nav-dropdown-trigger">IPOs <span style="font-size:10px;">▼</span></a>
					<div class="nav-dropdown-menu">
						<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>">Upcoming</a>
						<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">Open now</a>
						<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>">Recently listed</a>
						<a href="<?php echo esc_url( home_url( '/ipo-calendar/' ) ); ?>">IPO calendar</a>
					</div>
				</div>
				<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" title="Live GMP tracker (unofficial)">GMP <span class="badge-unofficial">Unofficial</span></a>
				<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>">Allotment</a>
				<a href="<?php echo esc_url( home_url( '/category/subscription-update/' ) ); ?>">Subscription</a>
				<a href="<?php echo esc_url( home_url( '/category/ipo-guides/' ) ); ?>">Guides</a>
				<a href="<?php echo esc_url( home_url( '/category/ipo-news-analysis/' ) ); ?>">News</a>
				<?php if ( defined( 'IPOB_ACCOUNTS_VERSION' ) && is_user_logged_in() ) : ?>
					<a href="<?php echo esc_url( home_url( '/reader-profile/' ) ); ?>" class="mobile-only-link">👤 My Profile</a>
					<a href="<?php echo esc_url( wp_logout_url( home_url( '/' ) ) ); ?>" class="mobile-only-link" style="color:var(--brand-accent);">Sign Out</a>
				<?php endif; ?>
			</nav>

			<div class="header-actions">
				<a href="<?php echo esc_url( home_url( '/?s=' ) ); ?>" class="btn-icon header-search-btn" aria-label="Search" title="Search IPOs & Articles">🔍</a>
				<?php if ( defined( 'IPOB_ACCOUNTS_VERSION' ) ) : ?>
					<?php if ( is_user_logged_in() ) : ?>
						<a href="<?php echo esc_url( home_url( '/reader-profile/' ) ); ?>" class="reader-pill" title="My Reader Profile">
							<span class="reader-avatar-xs" style="padding:0; overflow:hidden; background:transparent;">
								<img src="<?php echo esc_url( function_exists( 'ipob_get_reader_avatar_url' ) ? ipob_get_reader_avatar_url( wp_get_current_user()->ID ) : '' ); ?>" alt="<?php echo esc_attr( wp_get_current_user()->display_name ); ?>" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
							</span>
							<span class="reader-name-short"><?php echo esc_html( wp_trim_words( wp_get_current_user()->display_name ?: 'Reader', 1, '' ) ); ?></span>
						</a>
					<?php else : ?>
						<button type="button" class="btn-auth-header js-ipob-open-auth">
							Sign In
						</button>
					<?php endif; ?>
				<?php else : ?>
					<a href="<?php echo esc_url( home_url( '/about-us/' ) ); ?>" class="btn-auth-header" style="text-decoration:none; display:inline-flex; align-items:center;">
						Sign In
					</a>
				<?php endif; ?>
				<button class="btn-icon" id="theme-toggle" aria-label="Toggle Dark Mode" title="Toggle Dark/Light Mode">
					🌓
				</button>
				<button class="btn-icon mobile-menu-toggle" id="mobile-menu-btn" aria-label="Open Navigation Menu">
					☰
				</button>
			</div>
		</div>

		<!-- QUICK FILTER CHIPS (MAX 5) -->
		<?php
		$chip_upcoming  = is_page( 'upcoming-ipos' ) || is_page( 'ipo-calendar' );
		$chip_open      = is_page( 'open-ipos' );
		$chip_gmp       = is_page( 'gmp-updates' ) || is_page( 'gmp-tracker' );
		$chip_allotment = is_page( 'check-allotment' );
		$chip_listed    = is_page( 'listed-ipos' );
		?>
		<div class="sub-nav-bar">
			<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>" class="sub-nav-chip<?php echo $chip_upcoming ? ' active' : ''; ?>">Upcoming</a>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="sub-nav-chip<?php echo $chip_open ? ' active' : ''; ?>">Open</a>
			<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" class="sub-nav-chip<?php echo $chip_gmp ? ' active' : ''; ?>">GMP</a>
			<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>" class="sub-nav-chip<?php echo $chip_allotment ? ' active' : ''; ?>">Allotment</a>
			<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>" class="sub-nav-chip<?php echo $chip_listed ? ' active' : ''; ?>">Listed</a>
		</div>
	</div>
</header>
