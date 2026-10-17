<?php
/**
 * /ipo/ archive with filters (status, board, year); /ipo/<year>/, /ipo/sme/, /ipo/mainboard/ are presets.
 */

defined( 'ABSPATH' ) || exit;

$f    = $view['filters'];
$base = home_url( '/ipo/' );
?>
<article class="ipob-hub ipob-hub--archive">
	<nav class="ipob-hub-crumbs" aria-label="Breadcrumb">
		<a href="<?php echo esc_url( home_url( '/' ) ); ?>">Home</a> ›
		<?php if ( $f['board'] || $f['year'] || $f['status'] ) : ?>
			<a href="<?php echo esc_url( $base ); ?>">IPOs</a> › <span aria-current="page"><?php echo esc_html( $view['title'] ); ?></span>
		<?php else : ?>
			<span aria-current="page">IPOs</span>
		<?php endif; ?>
	</nav>
	<header class="ipob-hub-header">
		<h1><?php echo esc_html( $view['title'] ); ?></h1>
	</header>

	<form class="ipob-hub-filters" method="get" action="<?php echo esc_url( $base ); ?>">
		<label>Status
			<select name="status">
				<option value="">Any</option>
				<?php foreach ( IPOB_HUBS_STATUSES as $s ) : ?>
					<option value="<?php echo esc_attr( $s ); ?>" <?php selected( $f['status'], $s ); ?>><?php echo esc_html( ipob_hubs_status_label( $s ) ); ?></option>
				<?php endforeach; ?>
			</select>
		</label>
		<label>Board
			<select name="board">
				<option value="">Any</option>
				<option value="mainboard" <?php selected( $f['board'], 'mainboard' ); ?>>Mainboard</option>
				<option value="sme" <?php selected( $f['board'], 'sme' ); ?>>SME</option>
			</select>
		</label>
		<label>Year
			<input type="number" name="year" min="2000" max="2100" value="<?php echo esc_attr( $f['year'] ); ?>" inputmode="numeric">
		</label>
		<button type="submit">Filter</button>
	</form>

	<?php if ( ! empty( $view['items'] ) ) : ?>
		<div class="ipob-table-container">
			<table class="ipob-hub-table ipob-archive-table">
				<thead>
					<tr>
						<th scope="col">Company / Issue</th>
						<th scope="col">Board</th>
						<th scope="col">Status</th>
						<th scope="col">Key Date</th>
						<th scope="col">Coverage</th>
					</tr>
				</thead>
				<tbody>
					<?php foreach ( $view['items'] as $it ) : ?>
						<tr>
							<td class="ipob-company-cell">
								<a href="<?php echo esc_url( $it['url'] ); ?>" class="ipob-hub-link"><?php echo esc_html( $it['name'] ); ?></a>
							</td>
							<td>
								<?php if ( ! empty( $it['board'] ) ) : ?>
									<span class="ipob-badge"><?php echo 'sme' === $it['board'] ? 'SME' : 'Mainboard'; ?></span>
								<?php else : ?>
									<span class="ipob-muted">—</span>
								<?php endif; ?>
							</td>
							<td>
								<?php if ( ! empty( $it['status'] ) ) : ?>
									<span class="ipob-badge ipob-status-<?php echo esc_attr( $it['status'] ); ?>"><?php echo esc_html( ipob_hubs_status_label( $it['status'] ) ); ?></span>
								<?php else : ?>
									<span class="ipob-muted">—</span>
								<?php endif; ?>
							</td>
							<td>
								<?php if ( ! empty( $it['date'] ) ) : ?>
									<time datetime="<?php echo esc_attr( $it['date'] ); ?>"><?php echo esc_html( wp_date( 'j M Y', strtotime( $it['date'] ) ) ); ?></time>
								<?php else : ?>
									<span class="ipob-muted">—</span>
								<?php endif; ?>
							</td>
							<td>
								<span class="ipob-hub-count"><?php echo esc_html( sprintf( _n( '%d article', '%d articles', $it['posts'], 'ipob-hubs' ), $it['posts'] ) ); ?></span>
							</td>
						</tr>
					<?php endforeach; ?>
				</tbody>
			</table>
		</div>
	<?php else : ?>
		<p class="ipob-empty-state">No IPO hubs match these filters yet.</p>
	<?php endif; ?>
</article>
