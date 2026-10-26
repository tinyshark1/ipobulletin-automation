<?php
/**
 * IPO Bulletin v4 - Reader Discussions Template
 * Enforces logged-in commenting, scam-free policy reminders,
 * reader display names (no emails), and UGC reporting.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

if ( post_password_required() ) {
	return;
}

// Check if commenting is allowed for this post category/type
$comments_allowed = function_exists( 'ipob_accounts_is_commenting_allowed' ) ? ipob_accounts_is_commenting_allowed() : true;

if ( ! $comments_allowed ) {
	return; // Comments restricted on market analysis posts at launch
}
?>

<div id="comments" class="comments-area" style="margin-top:36px; padding-top:28px; border-top:1px solid var(--border-color);">
	<div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px;">
		<h3 class="section-title" style="margin-bottom:0;">
			💬 Reader Discussions & Insights
			<?php if ( get_comments_number() > 0 ) : ?>
				<span style="font-size:14px; color:var(--text-muted); font-weight:500;">(<?php echo get_comments_number(); ?>)</span>
			<?php endif; ?>
		</h3>
	</div>

	<!-- COMMUNITY POLICY BANNER -->
	<div class="ipob-comment-policy-banner">
		<strong>Community Policy:</strong> IPO Bulletin is an informational research desk. Comments offering stock tips, buy/sell targets, price calls, or Telegram/WhatsApp solicitations are prohibited and removed immediately. Keep discussions grounded in regulatory filings.
	</div>

	<!-- COMMENT FORM (LOGGED-IN VS LOGGED-OUT) -->
	<?php if ( is_user_logged_in() ) : ?>
		<?php $current_reader = wp_get_current_user(); ?>
		<div class="comment-respond-card" style="background:var(--bg-surface); border:1px solid var(--border-color); border-radius:10px; padding:20px; margin-bottom:28px;">
			<div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
				<div class="author-avatar" style="width:32px; height:32px; padding:0; overflow:hidden; background:transparent;">
					<img src="<?php echo esc_url( function_exists( 'ipob_get_reader_avatar_url' ) ? ipob_get_reader_avatar_url( $current_reader->ID ) : '' ); ?>" alt="<?php echo esc_attr( $current_reader->display_name ); ?>" style="width:100%; height:100%; border-radius:50%; object-fit:cover;">
				</div>
				<div>
					<strong style="font-size:14px; color:var(--text-main);"><?php echo esc_html( $current_reader->display_name ); ?></strong>
					<span class="badge-teal" style="font-size:11px; padding:2px 6px; margin-left:6px;">Signed-in reader</span>
				</div>
			</div>

			<form action="<?php echo esc_url( site_url( '/wp-comments-post.php' ) ); ?>" method="post" id="commentform" class="comment-form">
				<textarea id="comment" name="comment" class="question-input" rows="3" placeholder="Share your analysis or question about this IPO's financials..." required style="margin-bottom:12px;"></textarea>
				<input type="hidden" name="comment_post_ID" value="<?php echo esc_attr( get_the_ID() ); ?>" id="comment_post_ID">
				<input type="hidden" name="comment_parent" id="comment_parent" value="0">
				
				<div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
					<span style="font-size:12px; color:var(--text-muted);">First comments are held briefly for editorial review.</span>
					<button type="submit" class="btn-primary" style="padding:8px 18px; font-size:13px;">Post Comment</button>
				</div>
			</form>
		</div>
	<?php else : ?>
		<!-- LOGGED OUT DISCUSSION GATE -->
		<div class="ipob-comment-gate">
			<div class="ipob-comment-gate-title">Join the Discussion</div>
			<p class="ipob-comment-gate-desc">
				Only registered readers can post comments to keep discussions insightful and free of scam tips. Passwordless email login takes less than 30 seconds.
			</p>
			<button type="button" class="btn-primary js-ipob-open-auth" style="margin: 0 auto; display:inline-flex;">
				Log In or Sign Up with Email →
			</button>
		</div>
	<?php endif; ?>

	<!-- COMMENTS LIST -->
	<?php if ( have_comments() ) : ?>
		<ol class="comment-list" style="list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:16px;">
			<?php
			wp_list_comments( array(
				'style'       => 'ol',
				'short_ping'  => true,
				'avatar_size' => 36,
				'callback'    => 'ipob_v4_comment_callback',
				'max_depth'   => 2,
			) );
			?>
		</ol>

		<?php the_comments_pagination(); ?>
	<?php else : ?>
		<div class="empty-state-box" style="padding:24px 16px; margin-top:16px;">
			<p style="margin:0; font-size:14px; color:var(--text-muted);">No comments yet on this analysis. Be the first reader to share your perspective!</p>
		</div>
	<?php endif; ?>
</div>

<?php
// Output UGC Schema
if ( function_exists( 'ipob_accounts_render_ugc_schema' ) ) {
	ipob_accounts_render_ugc_schema( get_the_ID() );
}
