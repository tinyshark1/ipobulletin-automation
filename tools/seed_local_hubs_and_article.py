"""
Seed Local WordPress with 3 Hubs and 1 Living Article for review screenshots.
Hub 1: Open IPO Hub (/ipo/tonbo-imaging-ipo/)
Hub 2: Upcoming IPO Hub (/ipo/vans-electro-ipo/)
Hub 3: Listed IPO Hub (/ipo/tata-capital-ipo/)
Article: Living Article with Live Update Timeline & Audio Player Card
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHP_EXE = ROOT / "scratch" / "php" / "php.exe"
WP_DIR = ROOT / "scratch" / "wordpress"

SEED_PHP = """<?php
define( 'WP_INSTALLING', false );
require_once __DIR__ . '/wp-load.php';
require_once ABSPATH . 'wp-admin/includes/taxonomy.php';

echo "[SEED] Starting local hubs and articles seeding...\\n";

// Ensure ipob_ipo taxonomy exists
if ( ! taxonomy_exists( 'ipob_ipo' ) ) {
    register_taxonomy( 'ipob_ipo', array( 'post' ), array(
        'labels' => array( 'name' => 'IPOs', 'singular_name' => 'IPO' ),
        'public' => true,
        'rewrite' => array( 'slug' => 'ipo', 'with_front' => false ),
        'query_var' => 'ipob_ipo',
    ) );
}

// 1. Seed 3 Hub Terms
$hubs = array(
    'tonbo-imaging-ipo' => array(
        'name'        => 'Tonbo Imaging Limited IPO',
        'description' => 'Comprehensive financial intelligence, live bidding metrics, anchor allocations, and regulatory filings for Tonbo Imaging Limited.',
        'meta'        => array(
            'status'       => 'open',
            'board'        => 'mainboard',
            'open_date'    => '2026-10-16',
            'close_date'   => '2026-10-20',
            'listing_date' => '2026-10-23',
        ),
    ),
    'vans-electro-ipo' => array(
        'name'        => 'Vans Electro Limited IPO',
        'description' => 'SME platform initial public offering intelligence, promoter backgrounds, order book metrics, and listing roadmap for Vans Electro Limited.',
        'meta'        => array(
            'status'       => 'upcoming',
            'board'        => 'sme',
            'open_date'    => '2026-10-24',
            'close_date'   => '2026-10-28',
            'listing_date' => '2026-11-02',
        ),
    ),
    'tata-capital-ipo' => array(
        'name'        => 'Tata Capital Limited IPO',
        'description' => 'Historical initial public offering documentation, anchor allocations, listing debut statistics, and ongoing secondary market disclosures for Tata Capital Limited.',
        'meta'        => array(
            'status'       => 'listed',
            'board'        => 'mainboard',
            'open_date'    => '2026-10-06',
            'close_date'   => '2026-10-08',
            'listing_date' => '2026-10-14',
            'nse_symbol'   => 'TATACAP',
            'bse_code'     => '544001',
        ),
    ),
);

$term_ids = array();
foreach ( $hubs as $slug => $data ) {
    $term = get_term_by( 'slug', $slug, 'ipob_ipo' );
    if ( ! $term ) {
        $res = wp_insert_term( $data['name'], 'ipob_ipo', array(
            'slug'        => $slug,
            'description' => $data['description'],
        ) );
        if ( is_wp_error( $res ) ) {
            echo "[SEED ERROR] Failed to create term {$slug}: " . $res->get_error_message() . "\\n";
            continue;
        }
        $tid = $res['term_id'];
        echo "[SEED] Created term '{$data['name']}' (slug: {$slug}, ID: {$tid})\\n";
    } else {
        $tid = $term->term_id;
        wp_update_term( $tid, 'ipob_ipo', array(
            'name'        => $data['name'],
            'description' => $data['description'],
        ) );
        echo "[SEED] Term '{$slug}' already exists (ID: {$tid})\\n";
    }
    $term_ids[$slug] = $tid;

    foreach ( $data['meta'] as $k => $v ) {
        update_term_meta( $tid, $k, $v );
    }
}

// 2. Seed Living Article for Tonbo Imaging
$living_slug = 'tonbo-imaging-ipo-day-2-subscription-live';
$living_post = get_page_by_path( $living_slug, OBJECT, 'post' );

$living_content = <<<EOD
<p class="article-lead">Tonbo Imaging Limited entered the second day of public bidding on Dalal Street with accelerating participation from retail and non-institutional bidders, taking overall issue subscription to 7.77 times by 1:00 PM IST.</p>

<div class="ipob-update-timeline" aria-label="Article update history">
  <div class="ipob-update ipob-whatchanged" data-milestone="day-2-subscription" data-day="2026-10-18">
    <div class="ipob-update-header">
      <span class="ipob-update-badge">Live Update</span>
      <time class="ipob-update-time">18 Oct 2026, 01:15 PM IST</time>
    </div>
    <div class="ipob-update-body">
      <h4 class="ipob-update-headline">Live IPO Lifecycle Update: Tonbo Imaging Limited (Day 2 Subscription)</h4>
      <p class="ipob-update-meaning">Retail bids reached 8.12x the shares reserved by 1:00 PM, taking cumulative total subscription to 7.77x across all bidder categories.</p>
      <div class="ipob-update-facts">
        <span class="ipob-fact-pill"><strong>Total Sub:</strong> 7.77x</span>
        <span class="ipob-fact-pill"><strong>Retail (RII):</strong> 8.12x</span>
        <span class="ipob-fact-pill"><strong>QIB (Institutions):</strong> 6.45x</span>
        <span class="ipob-fact-pill"><strong>NII (HNI):</strong> 9.80x</span>
        <span class="ipob-fact-pill"><strong>Unofficial GMP:</strong> +₹125 (+24%)</span>
      </div>
    </div>
  </div>
  <ul class="ipob-timeline-history">
    <li class="ipob-timeline-item" data-milestone="day-1-subscription" data-day="2026-10-17"><time>17 Oct</time>: Day 1 bidding concluded with 2.85x overall subscription led by strong non-institutional interest.</li>
    <li class="ipob-timeline-item" data-milestone="issue-opens" data-day="2026-10-16"><time>16 Oct</time>: Issue opened for public subscription with a price band of ₹514 to ₹541 per equity share.</li>
  </ul>
</div>

<h2>Issue Structure and Bidding Breakdown</h2>
<p>The ₹1,250 crore public offer comprises a fresh issue of ₹850 crore and an offer for sale (OFS) of ₹400 crore by existing promoters and financial investors. The price band has been fixed at ₹514 to ₹541 per equity share of face value ₹2 each.</p>

<div class="table-scroll-hint">👉 Scroll / swipe table horizontally to view all columns</div>
<div class="ipob-table-wrapper">
  <table class="ipob-table">
    <thead>
      <tr>
        <th>Bidder Category</th>
        <th>Shares Offered</th>
        <th>Shares Bid</th>
        <th>Times Subscribed</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Qualified Institutional Buyers (QIB)</strong></td>
        <td class="tnum">6,500,000</td>
        <td class="tnum">41,925,000</td>
        <td class="tnum font-bold">6.45x</td>
      </tr>
      <tr>
        <td><strong>Non-Institutional Investors (NII)</strong></td>
        <td class="tnum">3,250,000</td>
        <td class="tnum">31,850,000</td>
        <td class="tnum font-bold">9.80x</td>
      </tr>
      <tr>
        <td><strong>Retail Individual Investors (RII)</strong></td>
        <td class="tnum">7,583,333</td>
        <td class="tnum">61,576,664</td>
        <td class="tnum font-bold" style="color:var(--color-gain);">8.12x</td>
      </tr>
      <tr style="background:var(--bg-muted); font-weight:700;">
        <td><strong>Total Issue</strong></td>
        <td class="tnum">17,333,333</td>
        <td class="tnum">135,351,664</td>
        <td class="tnum font-bold" style="color:var(--brand-accent);">7.77x</td>
      </tr>
    </tbody>
  </table>
</div>

<h2>Peer Comparison and Financial Benchmarks</h2>
<p>Tonbo Imaging develops advanced electro-optics, night vision, and autonomous surveillance payloads for defense, aerospace, and critical infrastructure monitoring. At the upper band of ₹541, the company is valued at an annualized P/E multiple of 38.2x FY26 earnings, comparing favorably with listed domestic peers.</p>
EOD;

if ( ! $living_post ) {
    $pid = wp_insert_post( array(
        'post_title'   => 'Tonbo Imaging IPO Day 2 Subscription Live: Retail Portion Overbooked 8.12x as Demand Surges',
        'post_name'    => $living_slug,
        'post_content' => $living_content,
        'post_status'  => 'publish',
        'post_type'    => 'post',
        'post_author'  => 1,
    ) );
    update_post_meta( $pid, '_ipob_living_article', 1 );
    update_post_meta( $pid, '_ipob_audio_file', 'https://ipobulletin.com/wp-content/uploads/audio/tonbo-imaging-day-2-brief.mp3' );
    wp_set_object_terms( $pid, array( $term_ids['tonbo-imaging-ipo'] ), 'ipob_ipo' );
    echo "[SEED] Created Living Article for Tonbo Imaging (ID: {$pid})\\n";
} else {
    wp_update_post( array(
        'ID'           => $living_post->ID,
        'post_title'   => 'Tonbo Imaging IPO Day 2 Subscription Live: Retail Portion Overbooked 8.12x as Demand Surges',
        'post_content' => $living_content,
    ) );
    update_post_meta( $living_post->ID, '_ipob_living_article', 1 );
    wp_set_object_terms( $living_post->ID, array( $term_ids['tonbo-imaging-ipo'] ), 'ipob_ipo' );
    echo "[SEED] Updated Living Article for Tonbo Imaging (ID: {$living_post->ID})\\n";
}

// 3. Seed supporting article for Tonbo Imaging
$art2_slug = 'tonbo-imaging-ipo-anchor-book-analysis';
$art2_post = get_page_by_path( $art2_slug, OBJECT, 'post' );
if ( ! $art2_post ) {
    $pid2 = wp_insert_post( array(
        'post_title'   => 'Tonbo Imaging IPO Anchor Allocation: Global Sovereign and Mutual Funds Secure ₹375 Cr',
        'post_name'    => $art2_slug,
        'post_content' => '<p>Tonbo Imaging Limited finalized the allocation of 6,931,608 equity shares to anchor investors at the upper price band of ₹541 per share ahead of its public offer opening.</p>',
        'post_status'  => 'publish',
        'post_type'    => 'post',
        'post_author'  => 1,
    ) );
    wp_set_object_terms( $pid2, array( $term_ids['tonbo-imaging-ipo'] ), 'ipob_ipo' );
    echo "[SEED] Created supporting article for Tonbo (ID: {$pid2})\\n";
}

// 4. Seed article for Vans Electro
$vans_slug = 'vans-electro-ipo-sme-analysis';
$vans_post = get_page_by_path( $vans_slug, OBJECT, 'post' );
if ( ! $vans_post ) {
    $pid3 = wp_insert_post( array(
        'post_title'   => 'Vans Electro SME IPO: Issue Structure, Working Capital Expansion & Valuation Thesis',
        'post_name'    => $vans_slug,
        'post_content' => '<p>Vans Electro Limited has filed its red herring prospectus for a ₹450 crore initial public offer on the NSE Emerge platform, targeting electrical equipment manufacturing scale.</p>',
        'post_status'  => 'publish',
        'post_type'    => 'post',
        'post_author'  => 1,
    ) );
    wp_set_object_terms( $pid3, array( $term_ids['vans-electro-ipo'] ), 'ipob_ipo' );
    echo "[SEED] Created article for Vans Electro (ID: {$pid3})\\n";
}

// 5. Seed articles for Tata Capital (Listed)
$tata_slug = 'tata-capital-ipo-listing-debut-analysis';
$tata_post = get_page_by_path( $tata_slug, OBJECT, 'post' );
if ( ! $tata_post ) {
    $pid4 = wp_insert_post( array(
        'post_title'   => 'Tata Capital Lists at 28% Premium on NSE & BSE: Valuation Multiples and Long-Term Outlook',
        'post_name'    => $tata_slug,
        'post_content' => '<p>Shares of Tata Capital Limited made a blockbuster debut on the National Stock Exchange and Bombay Stock Exchange, opening at ₹410 per share against an issue price of ₹320.</p>',
        'post_status'  => 'publish',
        'post_type'    => 'post',
        'post_author'  => 1,
    ) );
    wp_set_object_terms( $pid4, array( $term_ids['tata-capital-ipo'] ), 'ipob_ipo' );
    echo "[SEED] Created article for Tata Capital (ID: {$pid4})\\n";
}

// Flush rewrite rules
global $wp_rewrite;
$wp_rewrite->flush_rules();

echo "[SEED COMPLETE] All hubs, terms, and articles successfully seeded!\\n";
"""

def main():
    seed_file = WP_DIR / "seed_hubs.php"
    seed_file.write_text(SEED_PHP, encoding="utf-8")
    print(f"Running seeding via {PHP_EXE}...")
    res = subprocess.run([str(PHP_EXE), str(seed_file)], capture_output=True, text=True, cwd=str(WP_DIR))
    print(res.stdout)
    if res.returncode != 0:
        print("[ERROR] Seeding failed:")
        print(res.stderr)
        return False
    return True

if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ok = main()
    if not ok:
        sys.exit(1)
