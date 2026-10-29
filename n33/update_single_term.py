with open('wp-theme/ipobulletin-v4-409/single-ipob_term.php', 'r', encoding='utf-8') as f:
    c = f.read()

target = """\t<p style="font-size:13px;">Next: <a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">open IPOs</a> ·"""

mentioned_block = """\t<?php
\t// Mentioned in (N33 §1.5): up to 5 recent posts mentioning this term
\t$clean_keyword = preg_replace( '/\s*\(.*?\)/', '', get_the_title( $term_id ) );
\t$recent_posts = get_posts( array(
\t\t'post_type'      => 'post',
\t\t'posts_per_page' => 5,
\t\t'post_status'    => 'publish',
\t\t's'              => $clean_keyword,
\t) );
\tif ( ! empty( $recent_posts ) ) : ?>
\t\t<section class="hero-card" style="margin:18px 0; padding:16px;">
\t\t\t<h2 style="font-size:16px; margin:0 0 10px; font-weight:700;">Mentioned in recent coverage</h2>
\t\t\t<ul style="padding-left:18px; margin:0; line-height:1.6;">
\t\t\t\t<?php foreach ( $recent_posts as $rp ) : ?>
\t\t\t\t\t<li style="margin-bottom:6px;">
\t\t\t\t\t\t<a href="<?php echo esc_url( get_permalink( $rp ) ); ?>" style="font-weight:600; color:var(--brand-primary, #1e3a8a); text-decoration:none;">
\t\t\t\t\t\t\t<?php echo esc_html( get_the_title( $rp ) ); ?>
\t\t\t\t\t\t</a>
\t\t\t\t\t\t<span class="post-meta-date" style="font-size:12px; margin-left:6px;"><?php echo esc_html( get_the_date( 'd M Y', $rp ) ); ?></span>
\t\t\t\t\t</li>
\t\t\t\t<?php endforeach; ?>
\t\t\t</ul>
\t\t</section>
\t<?php endif; ?>

\t<p style="font-size:13px;">Next: <a href="<?php echo esc_url( home_url( '/open-ipos/' ) ); ?>">open IPOs</a> ·"""

if target in c:
    c = c.replace(target, mentioned_block)
    with open('wp-theme/ipobulletin-v4-409/single-ipob_term.php', 'w', encoding='utf-8') as f:
        f.write(c)
    print('Added Mentioned in section to single-ipob_term.php')
else:
    print('WARNING: target not found')
