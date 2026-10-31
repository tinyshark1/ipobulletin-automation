<?php
/** A glossary term (N15): definition, worked example, 3-question FAQ, related terms, reviewed date. */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();
while ( have_posts() ) :
	the_post();
	$term_id   = get_the_ID();
	$reviewed  = (string) get_post_meta( $term_id, '_ipob_reviewed', true );
	$example   = (string) get_post_meta( $term_id, '_ipob_example', true );
	$source    = (string) get_post_meta( $term_id, '_ipob_source', true );
	$faq       = json_decode( (string) get_post_meta( $term_id, '_ipob_faq', true ), true );
	$related   = json_decode( (string) get_post_meta( $term_id, '_ipob_related', true ), true );
	?>
<main class="container" style="padding-top:24px; padding-bottom:32px; max-width:820px;">
	<nav aria-label="Breadcrumb" class="post-meta-date" style="margin-bottom:10px;">
		<a href="<?php echo esc_url( home_url( '/' ) ); ?>">Home</a> ›
		<a href="<?php echo esc_url( home_url( '/glossary/' ) ); ?>">Glossary</a> ›
		<span><?php the_title(); ?></span>
	</nav>
	<h1 class="hero-title"><?php the_title(); ?></h1>
	<?php if ( $reviewed ) : ?><p class="post-meta-date">Reviewed on <?php echo esc_html( ipob_short_date( $reviewed ) ); ?><?php echo $source ? ' · Source: ' . esc_html( $source ) : ''; ?></p><?php endif; ?>

	<article class="entry-content" style="font-size:16px; line-height:1.7;"><?php the_content(); ?></article>

	<?php
	$term_id  = get_the_ID();
	$kind         = get_post_meta( $term_id, '_ipob_kind', true );
	$official_url = get_post_meta( $term_id, '_ipob_official_url', true );
	?>

	<?php if ( $example ) : ?>
		<section class="hero-card" style="margin:18px 0;">
			<h2 style="font-size:16px; margin:0 0 8px;">Worked example</h2>
			<p style="margin:0;"><?php echo esc_html( $example ); ?></p>
		</section>
	<?php endif; ?>

	<?php if ( 'entity' === $kind && $official_url ) : ?>
		<section class="hero-card" style="margin:18px 0;">
			<a href="<?php echo esc_url( $official_url ); ?>"
			   class="button button-primary"
			   target="_blank" rel="noopener noreferrer">
				Official website &rarr;
			</a>
		</section>
	<?php endif; ?>

	<?php if ( is_array( $faq ) && $faq ) : ?>
		<section class="hero-card" style="margin:18px 0;">
			<h2 style="font-size:16px; margin:0 0 8px;">Questions people ask</h2>
			<?php foreach ( $faq as $qa ) : ?>
				<details style="margin:8px 0;"><summary><strong><?php echo esc_html( $qa['q'] ?? '' ); ?></strong></summary><p><?php echo esc_html( $qa['a'] ?? '' ); ?></p></details>
			<?php endforeach; ?>
		</section>
	<?php endif; ?>

	<?php if ( is_array( $related ) && $related ) : ?>
		<section style="margin:18px 0;">
			<h2 style="font-size:16px; margin:0 0 8px;">Related terms</h2>
			<ul style="padding-left:18px;"><?php foreach ( $related as $slug ) : ?>
				<?php $post = get_page_by_path( $slug, OBJECT, 'ipob_term' ); if ( ! $post ) continue; ?>
				<li><a href="<?php echo esc_url( get_permalink( $post ) ); ?>"><?php echo esc_html( get_the_title( $post ) ); ?></a></li>
			<?php endforeach; ?></ul>
		</section>
	<?php endif; ?>

	<?php
	// Mentioned in (N33 §1.5): up to 5 recent posts mentioning this term (cached 12h)
	$transient_key = 'ipob_term_coverage_' . (int) $term_id;
	$recent_posts  = get_transient( $transient_key );
	if ( false === $recent_posts ) {
		$term_name    = get_the_title( $term_id );
		$recent_posts = get_posts( array(
			'post_type'      => 'post',
			'posts_per_page' => 5,
			'post_status'    => 'publish',
			's'              => $term_name,
		) );
		$cache_ttl = defined( 'HOUR_IN_SECONDS' ) ? 12 * HOUR_IN_SECONDS : 43200;
		set_transient( $transient_key, $recent_posts, $cache_ttl );
	}
	if ( ! empty( $recent_posts ) && is_array( $recent_posts ) ) : ?>
		<section class="hero-card" style="margin:18px 0; padding:16px;">
			<h2 style="font-size:16px; margin:0 0 10px; font-weight:700;">Mentioned in recent coverage</h2>
			<ul style="padding-left:18px; margin:0; line-height:1.6;">
				<?php foreach ( $recent_posts as $rp ) : ?>
					<li style="margin-bottom:6px;">
						<a href="<?php echo esc_url( get_permalink( $rp ) ); ?>" style="font-weight:600; color:var(--brand-primary, #1e3a8a); text-decoration:none;">
							<?php echo esc_html( get_the_title( $rp ) ); ?>
						</a>
						<span class="post-meta-date" style="font-size:12px; margin-left:6px;"><?php echo esc_html( get_the_date( 'd M Y', $rp ) ); ?></span>
					</li>
				<?php endforeach; ?>
			</ul>
		</section>
	<?php endif; ?>

	<p style="font-size:13px;">Next: <a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">open IPOs</a> ·
		<a href="<?php echo esc_url( home_url( '/upcoming-ipos/' ) ); ?>">upcoming IPOs</a> ·
		<a href="<?php echo esc_url( home_url( '/check-allotment/' ) ); ?>">check allotment</a>.</p>
	<p class="post-meta-date">This definition is information, not investment advice.</p>
	<?php
	if ( is_array( $faq ) && $faq ) {
		$schema = array(
			'@context'   => 'https://schema.org',
			'@type'      => 'FAQPage',
			'mainEntity' => array(),
		);
		foreach ( $faq as $qa ) {
			$schema['mainEntity'][] = array(
				'@type'          => 'Question',
				'name'           => $qa['q'] ?? '',
				'acceptedAnswer' => array( '@type' => 'Answer', 'text' => $qa['a'] ?? '' ),
			);
		}
		echo '<script type="application/ld+json">' . wp_json_encode( $schema ) . '</script>';
	}
	$crumbs = array(
		'@context'        => 'https://schema.org',
		'@type'           => 'BreadcrumbList',
		'itemListElement' => array(
			array( '@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url( '/' ) ),
			array( '@type' => 'ListItem', 'position' => 2, 'name' => 'Glossary', 'item' => home_url( '/glossary/' ) ),
			array( '@type' => 'ListItem', 'position' => 3, 'name' => get_the_title(), 'item' => get_permalink() ),
		),
	);
	echo '<script type="application/ld+json">' . wp_json_encode( $crumbs ) . '</script>';
endwhile;
get_footer();
