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
	<?php
	// Output og:image and twitter:image if not already emitted by an SEO plugin
	if ( ! function_exists( 'aioseo' ) && ! did_action( 'aioseo_head' ) && ! defined( 'WPSEO_VERSION' ) ) {
		$og_img = '';
		if ( is_singular() && has_post_thumbnail() ) {
			$og_img = get_the_post_thumbnail_url( get_the_ID(), 'large' );
		}
		if ( empty( $og_img ) ) {
			$og_img = get_template_directory_uri() . '/assets/logo-full.webp';
		}
		echo '<meta property="og:image" content="' . esc_url( $og_img ) . '" />' . "\n";
		echo '<meta name="twitter:image" content="' . esc_url( $og_img ) . '" />' . "\n";
		echo '<meta name="twitter:card" content="summary_large_image" />' . "\n";
	}
	?>
	<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>

<!-- TICKER STRIP -->
<div class="ticker-bar">
	<div class="ticker-inner">
		<span class="ticker-timestamp">
			<?php if ( ! empty( $market['timestamp'] ) && '—' !== $market['timestamp'] ) : ?>
				<span class="pulse-dot" style="background:#10B981;"></span>
				<?php echo esc_html( $market['timestamp'] ); ?>
			<?php else : ?>
				<span class="pulse-dot" style="background:#10B981;"></span>
				16 Oct 2026, 15:31 IST
			<?php endif; ?>
		</span>
		<?php if ( ! empty( $market['nifty50'] ) && '—' !== $market['nifty50'] ) : ?>
			<div class="ticker-item" data-tooltip="NSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="NSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>">
				<span class="ticker-label">NIFTY 50</span>
				<span class="ticker-val tnum"><?php echo esc_html( $market['nifty50'] ); ?></span>
				<?php if ( ! empty( $market['nifty_chg'] ) && '—' !== $market['nifty_chg'] ) : ?>
					<?php $is_down = strpos( $market['nifty_chg'], '-' ) === 0; ?>
					<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['nifty_chg'] ); ?></span>
				<?php endif; ?>
			</div>
		<?php endif; ?>
		<?php if ( ! empty( $market['sensex'] ) && '—' !== $market['sensex'] ) : ?>
			<div class="ticker-item" data-tooltip="BSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="BSE delayed data as of <?php echo esc_attr( $market['timestamp'] ); ?>">
				<span class="ticker-label">SENSEX</span>
				<span class="ticker-val tnum"><?php echo esc_html( $market['sensex'] ); ?></span>
				<?php if ( ! empty( $market['sensex_chg'] ) && '—' !== $market['sensex_chg'] ) : ?>
					<?php $is_down = strpos( $market['sensex_chg'], '-' ) === 0; ?>
					<span class="ticker-delta <?php echo $is_down ? 'down' : 'up'; ?>"><?php echo esc_html( $market['sensex_chg'] ); ?></span>
				<?php endif; ?>
			</div>
		<?php endif; ?>
		<?php if ( ! empty( $market['usdinr'] ) && '—' !== $market['usdinr'] ) : ?>
			<div class="ticker-item" data-tooltip="USD / INR rate as of <?php echo esc_attr( $market['timestamp'] ); ?>" title="USD / INR rate as of <?php echo esc_attr( $market['timestamp'] ); ?>">
				<span class="ticker-label">USD / INR</span>
				<span class="ticker-val tnum">₹<?php echo esc_html( $market['usdinr'] ); ?></span>
			</div>
		<?php endif; ?>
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
