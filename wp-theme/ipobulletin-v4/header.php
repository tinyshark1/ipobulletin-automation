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
			<span class="ticker-clock-time" data-ist-clock><?php echo esc_html( function_exists( 'ipob_get_current_ist_time' ) ? ipob_get_current_ist_time() : ( function_exists( 'ipob_ist_format' ) ? ( ipob_ist_format( 'now', 'j M Y, H:i' ) . ' IST' ) : date( 'j M Y, H:i' ) . ' IST' ) ); ?></span>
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
			<span class="ticker-source-label">Market data via IPO Bulletin</span>
		</span>
		<?php
		$mkt_closed = ( 'Closed' === ( $market['status'] ?? '' ) );
		$tip_suffix = $mkt_closed ? ( '(' . ( $market['status_text'] ?? 'Last close' ) . ')' ) : 'as of ' . ( $market['timestamp'] ?? '' );
		?>
		<div class="ticker-item" data-tooltip="NIFTY 50 <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['nifty_asof'] ?? $market['timestamp'] ) ); ?>" title="NIFTY 50 <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['nifty_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">NIFTY 50</span>
			<span class="ticker-val tnum"><?php echo esc_html( ! empty( $market['nifty50'] ) && '—' !== $market['nifty50'] ? $market['nifty50'] : 'Data updating' ); ?></span>
			<?php if ( ! empty( $market['nifty_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="BANK NIFTY <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['banknifty_asof'] ?? $market['timestamp'] ) ); ?>" title="BANK NIFTY <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['banknifty_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">BANK NIFTY</span>
			<span class="ticker-val tnum"><?php echo esc_html( ! empty( $market['banknifty'] ) && '—' !== $market['banknifty'] ? $market['banknifty'] : 'Data updating' ); ?></span>
			<?php if ( ! empty( $market['banknifty_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['banknifty_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['banknifty_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="SENSEX <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['sensex_asof'] ?? $market['timestamp'] ) ); ?>" title="SENSEX <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['sensex_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">SENSEX</span>
			<span class="ticker-val tnum"><?php echo esc_html( ! empty( $market['sensex'] ) && '—' !== $market['sensex'] ? $market['sensex'] : 'Data updating' ); ?></span>
			<?php if ( ! empty( $market['sensex_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="INDIA VIX <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['vix_asof'] ?? $market['timestamp'] ) ); ?>" title="INDIA VIX <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['vix_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">INDIA VIX</span>
			<span class="ticker-val tnum"><?php echo esc_html( ! empty( $market['vix'] ) && '—' !== $market['vix'] ? $market['vix'] : 'Data updating' ); ?></span>
			<?php if ( ! empty( $market['vix_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['vix_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['vix_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="Gold (COMEX futures, USD/oz) <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['gold_asof'] ?? $market['timestamp'] ) ); ?>" title="Gold (COMEX futures, USD/oz) <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['gold_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">Gold (USD/oz)</span>
			<span class="ticker-val tnum"><?php echo ( ! empty( $market['gold'] ) && '—' !== $market['gold'] && 'Data updating' !== $market['gold'] ) ? ( '$' . esc_html( $market['gold'] ) ) : 'Data updating'; ?></span>
			<?php if ( ! empty( $market['gold_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['gold_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['gold_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="Brent (futures, USD/bbl) <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['crude_asof'] ?? $market['timestamp'] ) ); ?>" title="Brent (futures, USD/bbl) <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['crude_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">Brent (USD/bbl)</span>
			<span class="ticker-val tnum"><?php echo ( ! empty( $market['crude'] ) && '—' !== $market['crude'] && 'Data updating' !== $market['crude'] ) ? ( '$' . esc_html( $market['crude'] ) ) : 'Data updating'; ?></span>
			<?php if ( ! empty( $market['crude_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['crude_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['crude_chg'] ); ?></span>
			<?php endif; ?>
		</div>
		<div class="ticker-item" data-tooltip="USD / INR rate <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['usdinr_asof'] ?? $market['timestamp'] ) ); ?>" title="USD / INR rate <?php echo esc_attr( $mkt_closed ? '(' . ( $market['status_text'] ?? 'Last close' ) . ')' : 'as of ' . ( $market['usdinr_asof'] ?? $market['timestamp'] ) ); ?>">
			<span class="ticker-label">USD / INR</span>
			<span class="ticker-val tnum"><?php echo ( ! empty( $market['usdinr'] ) && '—' !== $market['usdinr'] && 'Data updating' !== $market['usdinr'] ) ? ( '₹' . esc_html( $market['usdinr'] ) ) : 'Data updating'; ?></span>
			<?php if ( ! empty( $market['usdinr_chg'] ) ) : ?>
				<?php $is_down = strpos( $market['usdinr_chg'], '-' ) === 0; ?>
				<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['usdinr_chg'] ); ?></span>
			<?php endif; ?>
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
						<a href="<?php echo esc_url( home_url( '/recently-closed-ipos/' ) ); ?>">Recently closed</a>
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
			<a href="<?php echo esc_url( home_url( '/recently-closed-ipos/' ) ); ?>" class="sub-nav-chip">Closed</a>
			<a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>" class="sub-nav-chip<?php echo $chip_open ? ' active' : ''; ?>">Open</a>
			<a href="<?php echo esc_url( home_url( '/gmp-updates/' ) ); ?>" class="sub-nav-chip<?php echo $chip_gmp ? ' active' : ''; ?>">GMP</a>
			<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>" class="sub-nav-chip<?php echo $chip_allotment ? ' active' : ''; ?>">Allotment</a>
			<a href="<?php echo esc_url( home_url( '/listed-ipos/' ) ); ?>" class="sub-nav-chip<?php echo $chip_listed ? ' active' : ''; ?>">Listed</a>
		</div>
	</div>
</header>
