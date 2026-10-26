<?php
/** Glossary index at /glossary/ (N15): A-Z, grouped, every term linked. */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
$terms = function_exists( 'ipob_glossary_terms' ) ? ipob_glossary_terms() : array();
$groups = array();
foreach ( $terms as $slug => $t ) {
	$letter = strtoupper( mb_substr( ltrim( $t['title'] ), 0, 1 ) );
	$groups[ $letter ][ $slug ] = $t;
}
ksort( $groups );
?>
<main class="container" style="padding-top:24px; padding-bottom:32px;">
	<h1 class="hero-title">IPO glossary: <?php echo count( $terms ); ?> terms, in plain English</h1>
	<p class="hero-sub" style="max-width:760px;">Every term used on IPO Bulletin, defined in our own words, with a worked example. Reviewed against SEBI and exchange documents.</p>
	<nav class="ipob-az" aria-label="Jump to a letter" style="display:flex; flex-wrap:wrap; gap:8px; margin:16px 0 24px; font-weight:700;">
		<?php foreach ( array_keys( $groups ) as $letter ) : ?><a href="#letter-<?php echo esc_attr( $letter ); ?>"><?php echo esc_html( $letter ); ?></a><?php endforeach; ?>
	</nav>
	<?php foreach ( $groups as $letter => $items ) : ?>
		<section id="letter-<?php echo esc_attr( $letter ); ?>" style="margin-bottom:22px;">
			<h2 style="font-size:18px; margin:0 0 8px;"><?php echo esc_html( $letter ); ?></h2>
			<ul style="margin:0; padding-left:18px; line-height:1.9;">
				<?php foreach ( $items as $slug => $t ) : ?>
					<li><a href="<?php echo esc_url( $t['url'] ); ?>"><?php echo esc_html( $t['title'] ); ?></a></li>
				<?php endforeach; ?>
			</ul>
		</section>
	<?php endforeach; ?>
	<p class="post-meta-date">Definitions are information, not investment advice. Spotted an error? <a href="<?php echo esc_url( home_url( '/contact-us/' ) ); ?>">Tell us</a>.</p>
</main>
<?php get_footer();
