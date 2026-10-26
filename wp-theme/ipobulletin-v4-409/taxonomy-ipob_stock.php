<?php
/**
 * Stock hub landing page (/stocks/<company-slug>/).
 *
 * Key facts come from data/entity_map.json (open/licensed) and our own
 * price cache (api.ipobulletin.com). Fields without a source are omitted.
 * Layout follows the same fixed-section pattern as the IPO hub (C1).
 */
if ( ! defined( 'ABSPATH' ) ) exit;
get_header();

$term        = get_queried_object();
$term_name   = $term ? $term->name : 'Company Stock Hub';
$term_desc   = $term ? $term->description : '';
$term_slug   = $term ? $term->slug : '';

// Try to load live data from IPOB_Data
$live = array();
if ( class_exists( 'IPOB_Data' ) ) {
    $key = function_exists( 'ipob_match_key' ) ? ipob_match_key( $term_name ) : strtolower( term_name );
    foreach ( (array) IPOB_Data::get_merged_snapshot() as $row ) {
        $rk = function_exists( 'ipob_match_key' ) ? ipob_match_key( $row['name'] ?? '' ) : strtolower( (string)( $row['name'] ?? '' ) );
        if ( $rk === $key ) { $live = $row; break; }
    }
}

$f = function( $name, $default = '' ) use ( $live ) {
    if ( isset( $live[ $name ] ) && '' !== $live[ $name ] && null !== $live[ $name ] ) return $live[ $name ];
    return $default;
};

$nse_symbol  = (string) $f( 'nse_symbol', '' );
$bse_code    = (string) $f( 'bse_code', '' );
$sector      = (string) $f( 'sector', '' );
$listing_date = (string) $f( 'listing_date', '' );
$market_cap   = (string) $f( 'market_cap', '' );
$last_price   = (string) $f( 'last_price', '' );

// Determine exchanges
$exchanges = array();
if ( $nse_symbol ) $exchanges[] = 'NSE';
if ( $bse_code )   $exchanges[] = 'BSE';
$exchange_str = implode( ' / ', $exchanges );

$h1 = preg_replace( '/\s+Limited$/i', '', $term_name ) . ': Stock Price, Financials and News';
?>
<main class="container" style="padding-top:24px; padding-bottom:24px;">
    <div style="padding-bottom:16px;">
        <h1 class="hero-title" style="margin:10px 0 8px;"><?php echo esc_html( $h1 ); ?></h1>
        <?php if ( $term_desc ) : ?><p class="hero-sub"><?php echo esc_html( $term_desc ); ?></p><?php endif; ?>
    </div>

    <!-- KEY FACTS TABLE -->
    <section class="hero-card" id="facts" style="margin-bottom:24px;">
        <h2 style="font-size:16px; font-weight:700; margin:0 0 12px;">Key facts</h2>
        <table class="ipo-table" style="width:100%; border-collapse:collapse; font-size:14px;">
            <tbody>
                <?php if ( $nse_symbol ) : ?>
                <tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);">NSE symbol</td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="tnum"><?php echo esc_html( $nse_symbol ); ?></td></tr>
                <?php endif; ?>
                <?php if ( $bse_code ) : ?>
                <tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);">BSE code</td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="tnum"><?php echo esc_html( $bse_code ); ?></td></tr>
                <?php endif; ?>
                <?php if ( $exchange_str ) : ?>
                <tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);">Exchange</td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $exchange_str ); ?></td></tr>
                <?php endif; ?>
                <?php if ( $sector ) : ?>
                <tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);">Sector</td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( $sector ); ?></td></tr>
                <?php endif; ?>
                <?php if ( $listing_date ) : ?>
                <tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);">Listing date</td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);"><?php echo esc_html( function_exists( 'ipob_short_date' ) ? ipob_short_date( $listing_date ) : $listing_date ); ?></td></tr>
                <?php endif; ?>
                <?php if ( $market_cap ) : ?>
                <tr><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);">Market cap</td><td style="padding:6px 8px; border-bottom:1px solid var(--border-light);" class="tnum"><?php echo esc_html( $market_cap ); ?></td></tr>
                <?php endif; ?>
                <?php if ( $last_price ) : ?>
                <tr><td style="padding:6px 8px;">Last price</td><td style="padding:6px 8px;" class="tnum">Rs <?php echo esc_html( $last_price ); ?></td></tr>
                <?php endif; ?>
            </tbody>
        </table>
        <?php if ( ! $nse_symbol && ! $bse_code && ! $sector && ! $listing_date && ! $market_cap && ! $last_price ) : ?>
        <p style="font-size:14px; color:var(--text-muted);">Key facts not yet available. We update this page automatically when data is published.</p>
        <?php endif; ?>
    </section>

    <!-- ABOUT -->
    <section class="hero-card" id="about" style="margin-bottom:24px;">
        <h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">About <?php echo esc_html( preg_replace( '/\s+Limited$/i', '', $term_name ) ); ?></h2>
        <p style="font-size:15px; line-height:1.65; margin:0;">
            <?php echo esc_html( $term_name . ' is a publicly listed company on ' . $exchange_str . '.' ); ?>
        </p>
    </section>

    <!-- RELATED IPO -->
    <?php if ( function_exists( 'ipob_find_related_ipo' ) ) : ?>
        <?php $related_ipo = ipob_find_related_ipo( $term_slug ); ?>
        <?php if ( $related_ipo ) : ?>
        <section class="hero-card" id="related-ipo" style="margin-bottom:24px;">
            <h2 style="font-size:16px; font-weight:700; margin:0 0 8px;">Related IPO</h2>
            <p style="font-size:14px; margin:0;">
                <?php echo esc_html( 'See the ' . $related_ipo['name'] . ' IPO page for the original issue details.' ); ?>
                <a href="<?php echo esc_url( home_url( '/ipo/' . $related_ipo['slug'] . '/' ) ); ?>"><?php echo esc_html( $related_ipo['name'] . ' IPO' ); ?></a>
            </p>
        </section>
        <?php endif; ?>
    <?php endif; ?>

    <!-- LATEST POSTS -->
    <section class="hero-card" id="news" style="margin-bottom:24px;">
        <h2 class="section-title" style="font-size:16px; font-weight:700; margin:0 0 8px;">Latest updates</h2>
        <?php
        $per_page = 15;
        $paged = max( 1, (int) get_query_var( 'paged' ) );
        $args = array(
            'post_type'      => 'post',
            'post_status'    => 'publish',
            'posts_per_page' => $per_page,
            'paged'          => $paged,
            'orderby'        => 'date',
            'order'          => 'DESC',
            'tax_query'      => array( array(
                'taxonomy' => 'ipob_stock',
                'field'    => 'term_id',
                'terms'    => $term->term_id,
            ) ),
        );
        $q = new WP_Query( $args );
        if ( ! $q->have_posts() ) :
        ?>
        <p style="font-size:14px; color:var(--text-muted);">No posts yet about this stock. Check back after earnings or market news is published.</p>
        <?php else : ?>
        <ul style="list-style:none; padding:0; margin:0;">
            <?php while ( $q->have_posts() ) : $q->the_post(); ?>
            <li style="border-bottom:1px solid var(--border-light); padding:10px 0;">
                <strong><a href="<?php echo esc_url( get_permalink() ); ?>"><?php echo esc_html( get_the_title() ); ?></a></strong>
                <div class="post-meta-date" style="font-size:13px; color:var(--text-muted); margin-top:4px;"><?php echo esc_html( get_the_date( 'j M Y' ) ); ?></div>
                <div style="font-size:14px; color:var(--text-muted); margin-top:6px;"><?php echo esc_html( wp_trim_words( wp_strip_all_tags( get_the_excerpt() ), 24 ) ); ?></div>
            </li>
            <?php endwhile; ?>
        </ul>
        <?php if ( $q->found_posts > $per_page ) : ?>
        <nav class="pagination-wrapper" style="margin-top:14px;"><?php echo wp_kses_post( paginate_links( array( 'total' => (int) ceil( $q->found_posts / $per_page ) ) ) ); ?></nav>
        <?php endif; ?>
        <?php endif; wp_reset_postdata(); ?>
        </div>
    </section>

    <!-- FAQ -->
    <section class="hero-card" style="margin-bottom:24px;">
        <h2 style="font-size:16px; font-weight:700; margin:0 0 10px;">Frequently asked questions</h2>
        <details><summary><strong>How do I look up this stock?</strong></summary><p>Search by NSE symbol <?php echo esc_html( $nse_symbol ?: '—' ); ?> or BSE code <?php echo esc_html( $bse_code ?: '—' ); ?> on your broker's app.</p></details>
        <details><summary><strong>Where is the share registered?</strong></summary><p>Shares trade on <?php echo esc_html( $exchange_str ?: 'the exchanges' ); ?> in demat form through any registered DP.</p></details>
        <details><summary><strong>Is this investment advice?</strong></summary><p>No. Prices shown are from exchange feeds; always read the latest financials before deciding.</p></details>
    </section>

    <p style="font-size:12px; color:var(--text-muted);">
        Information, not investment advice. Prices are from exchange data cached by IPO Bulletin.
    </p>
    <p style="font-size:12px; color:var(--text-muted);">
        Updates to this page are written and published automatically by IPO Bulletin.
    </p>
</main>

<!-- FAQPage JSON-LD -->
<script type="application/ld+json">
<?php echo wp_json_encode( array(
    '@context' => 'https://schema.org',
    '@type'    => 'FAQPage',
    'mainEntity' => array(
        array( '@type' => 'Question', 'name' => 'How do I look up this stock?', 'acceptedAnswer' => array( '@type' => 'Answer', 'text' => 'Search by NSE symbol ' . $nse_symbol . ' or BSE code ' . $bse_code . ' on your broker app.' ) ),
        array( '@type' => 'Question', 'name' => 'Where is the share registered?', 'acceptedAnswer' => array( '@type' => 'Answer', 'text' => 'Shares trade on ' . $exchange_str . ' in demat form.' ) ),
        array( '@type' => 'Question', 'name' => 'Is this investment advice?', 'acceptedAnswer' => array( '@type' => 'Answer', 'text' => 'No. Prices are from exchange feeds; always read the latest financials before deciding.' ) ),
    ),
) ); ?>
</script>

<!-- BreadcrumbList -->
<?php
$breadcrumbs = array(
    '@context' => 'https://schema.org',
    '@type' => 'BreadcrumbList',
    'itemListElement' => array(
        array( '@type' => 'ListItem', 'position' => 1, 'name' => 'Home', 'item' => home_url( '/' ) ),
        array( '@type' => 'ListItem', 'position' => 2, 'name' => 'Stocks', 'item' => home_url( '/stocks/' ) ),
        array( '@type' => 'ListItem', 'position' => 3, 'name' => preg_replace( '/\s+Limited$/i', '', $term_name ), 'item' => home_url( '/stocks/' . ( $term_slug ?: strtolower( $term_name ) ) . '/' ) ),
    ),
);
echo '<script type="application/ld+json">' . wp_json_encode( $breadcrumbs ) . '</script>';
?>
<?php get_footer(); ?>
