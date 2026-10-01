<?php
/**
 * Test-only stand-in for the theme's market ticker, so tests can drive the hub hover previews:
 * an explicit data-ipob-term item, a hub link, a label-only item that resolves by name, and one that doesn't.
 */
add_action( 'wp_footer', function () {
	?>
	<div class="ipob-ticker" style="position:fixed;top:0;left:0;right:0;overflow:hidden;background:#0f172a;color:#fff;font:14px sans-serif;z-index:999">
		<ul class="ipob-test-marquee" style="display:flex;gap:24px;margin:0;padding:8px 16px;list-style:none;animation:ipob-scroll 30s linear infinite">
			<li><span data-ipob-term="index:nifty-50" tabindex="0">Nifty 50 (attr)</span></li>
			<li class="ticker-item">NIFTY 50 25,114.30 ▲ 0.42%</li>
			<li><a href="<?php echo esc_url( home_url( '/stock/acmerings/' ) ); ?>" style="color:#7dd3fc">ACMERINGS 339.00</a></li>
			<li class="ticker-item">UNKNOWNCO 1,234.00 ▼ 0.10%</li>
			<li class="ticker-item">NIFTY BANK 54,210.50 ▼ 0.21%</li>
			<li class="ticker-item">SENSEX 82,345.12 ▲ 0.38%</li>
		</ul>
	</div>
	<style>@keyframes ipob-scroll{from{transform:translateX(0)}to{transform:translateX(-10%)}}</style>
	<?php
} );
