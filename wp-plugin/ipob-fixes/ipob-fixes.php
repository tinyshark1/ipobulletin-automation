<?php
/**
 * Plugin Name: IPOB Site Fixes
 * Description: Security and content fixes for IPO Bulletin. Locks the ipob/v1 subscriber routes, hides "Investment Verdict" blocks and the "7-source fact-check" badges, renames the GMP source column, hides crypto/global widgets and pages, and unpublishes the 20 demo IPO pages. Deactivate to undo everything except the demo pages (those stay as drafts; republish them from IPO > All if ever needed).
 * Version: 1.8.8
 * Author: IPO Bulletin
 * Requires PHP: 7.4
 */
if (!defined('ABSPATH')) exit;

/* ---------- 1-3: lock the open REST routes ---------- */
function ipobf_is_admin_ctx() {
    return current_user_can('manage_options') || (function_exists('wp_doing_cron') && wp_doing_cron()) || (defined('WP_CLI') && WP_CLI);
}
add_filter('rest_endpoints', function ($eps) {
    foreach (['/ipob/v1/subscribers', '/ipob/v1/notify-subscribers'] as $route) {
        if (empty($eps[$route])) continue;
        foreach ($eps[$route] as $i => $h) {
            if (is_array($h) && isset($h['callback'])) {
                $eps[$route][$i]['permission_callback'] = 'ipobf_is_admin_ctx';
            }
        }
    }
    return $eps;
}, 999);
add_filter('rest_request_before_callbacks', function ($resp, $handler, $req) {
    if (strpos($req->get_route(), '/ipob/v1/stock-history') === 0 && $req->get_param('force') !== null && !ipobf_is_admin_ctx()) {
        $req->set_param('force', null);          // everyone else gets the cached copy
    }
    return $resp;
}, 10, 3);

/* ---------- 4, 5, 7, 8: clean the HTML ---------- */
function ipobf_clean($html) {
    if (!is_string($html) || $html === '') return $html;
    // 4. "Investment Verdict & Analytical Summary" block (div with only <p> children)
    $html = preg_replace('#<div[^>]*>\s*<p[^>]*>\s*Investment Verdict[^<]*</p>.*?</div>#si', '', $html);
    // 5. "Fact Checked & Verified • Corroborated across 7 ... sources" badge
    $html = preg_replace('#<div[^>]*>\s*<span[^>]*>\s*\x{2713}?\s*Fact Checked\s*&(?:amp;|\#038;)?\s*Verified\s*</span>.*?</div>#siu', '', $html);
    $html = preg_replace('#<span[^>]*>\s*\x{2713}?\s*Fact Checked\s*&(?:amp;|\#038;)?\s*Verified\s*</span>\s*(?:&bull;|\x{2022})?\s*Corroborated across [^<]*<strong>.*?</strong>\.?#siu', '', $html);
    // About page: "7-Source Fact-Checking Framework" section and sentence
    $html = preg_replace('#<h2[^>]*>\s*The 7-Source Fact-Checking Framework\s*</h2>.*?(?=<h2|</article|</main|<footer)#si', '', $html);
    $html = preg_replace('#Every financial metric published on this website must pass our mandatory\s*<strong>7-Source Fact-Checking Framework</strong>\.#si',
        'We link to primary sources (exchange disclosures and SEBI filings) wherever they are available.', $html);
    // 7. competitor name as GMP source
    $html = str_replace(['InvestorGain (unofficial grey-market tracker) (unofficial grey-market tracker)', 'InvestorGain (unofficial grey-market tracker)'],
        ['IPO Bulletin GMP (unofficial grey-market estimate)', 'IPO Bulletin GMP (unofficial)'], $html);
    // 8. crypto + global indices sidebar widgets
    $html = preg_replace('#<div class="widget">\s*<h2 class="widget-title">\s*(?:Cryptocurrencies|Global Indices)\s*</h2>.*?</div>#si', '', $html);
    return $html;
}

/* ---------- 1.1: structural clean-up of generated posts ---------- */
function ipobf_clean_text($t) {
    if (!is_string($t) || $t === '') return $t;
    // drop verdict lines (plain text inside schema/articleBody)
    $t = preg_replace('/^[^\n]*(?:Investment Verdict|Suitable For:|Key Watch Point:)[^\n]*\n?/mi', '', $t);
    $t = preg_replace('/^[^\n]*(?:Comparable [A-Za-z\/ ]*Peer [A-Z]\b|Sector (?:SME )?Peer[s A-Z]*\b)[^\n]*\n?/m', '', $t);
    $t = preg_replace('/Should (?:retail |HNI )?investors apply for (.+?)\?/i', 'What should investors check before applying for $1?', $t);
    $t = preg_replace('/Should investors (buy|sell|hold) ([^?]+)\?/i', 'What should investors know about $2?', $t);
    $t = str_ireplace(['Peer evaluation data pending verification', 'Peer comparison data pending verification', 'Pending verification'], ['Not disclosed', 'Not disclosed', 'Not disclosed'], $t);
    $t = str_replace('Sources cross-checked for this article:', 'Sources referenced:', $t);
    return $t;
}
function ipobf_clean_json_value($v, $key = '') {
    if (is_array($v)) {
        $isFaq = isset($v['@type']) && $v['@type'] === 'Question';
        // v1.8: drop unbacked credential / reviewer claims anywhere in the graph
        unset($v['hasCredential'], $v['reviewedBy']);
        // v1.8: author is always the organisation, never a person
        if (isset($v['author'])) {
            $v['author'] = ['@type' => 'Organization', 'name' => 'Team IPO Bulletin', 'url' => home_url('/about-us/')];
        }
        foreach ($v as $k => $x) $v[$k] = ipobf_clean_json_value($x, (string)$k);
        if ($isFaq && isset($v['name']) && is_string($v['name']) && strpos($v['name'], "\n") !== false) {
            $lines = array_values(array_filter(array_map('trim', explode("\n", $v['name']))));
            $v['name'] = $lines ? end($lines) : $v['name'];          // generator bug: question text carried the whole article
        }
        return $v;
    }
    if (!is_string($v)) return $v;
    $c = ipobf_clean_text($v);
    // v1.8.1: never blank a title field (e.g. "…Sector Peer Benchmarks…" headlines) — Google flags empty breadcrumb names
    if (trim($c) === '' && trim($v) !== '' && in_array($key, ['name', 'headline', 'alternativeHeadline', 'title'], true)) return $v;
    return $c;
}
function ipobf_clean_jsonld($json) {
    $data = json_decode(trim($json), true);
    if (!is_array($data)) return $json;
    $data = ipobf_clean_json_value($data);
    return "\n" . wp_json_encode($data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT) . "\n";
}
function ipobf_clean_jsonld_in_html($html) {
    return preg_replace_callback('#(<script[^>]*type=["\']application/ld\+json["\'][^>]*>)(.*?)(</script>)#si',
        function ($m) { return $m[1] . ipobf_clean_jsonld($m[2]) . $m[3]; }, $html);
}
function ipobf_dom_clean($html) {
    if (!is_string($html) || !preg_match('/Verdict|Suitable For|ending verification|Peer [A-Z]\b|ipo-editorial-review-badge|ld\+json|Should investors|cross-checked/i', $html)) return $html;
    if (!class_exists('DOMDocument')) return $html;
    $prev = libxml_use_internal_errors(true);
    $doc = new DOMDocument();
    $ok = $doc->loadHTML('<?xml encoding="utf-8"?><div id="ipobf-root">' . $html . '</div>', LIBXML_HTML_NOIMPLIED | LIBXML_HTML_NODEFDTD);
    libxml_clear_errors(); libxml_use_internal_errors($prev);
    if (!$ok) return $html;
    $xp = new DOMXPath($doc);
    $root = $xp->query('//div[@id="ipobf-root"]')->item(0);
    if (!$root) return $html;
    $top = function ($n) use ($root) { while ($n && $n->parentNode && !$n->parentNode->isSameNode($root)) $n = $n->parentNode; return ($n && $n->parentNode && $n->parentNode->isSameNode($root)) ? $n : null; };
    $txt = function ($n) { return $n ? trim(preg_replace('/\s+/u', ' ', $n->textContent)) : ''; };
    $kill = [];
    // verdict boxes / headings
    foreach (iterator_to_array($root->childNodes) as $n) {
        if (!($n instanceof DOMElement)) continue;
        $t = $txt($n);
        if ($n->tagName === 'div' && strlen($t) < 2500 && (preg_match('/^[^.]{0,60}Verdict/i', $t) || stripos($t, 'Suitable For:') !== false)) $kill[] = $n;
        elseif (preg_match('/^h[2-4]$/', $n->tagName) && stripos($t, 'Verdict') !== false) {
            $kill[] = $n;
            for ($s = $n->nextSibling; $s; $s = $s->nextSibling) {
                if ($s instanceof DOMElement && preg_match('/^h[1-3]$/', $s->tagName)) break;
                $kill[] = $s;
            }
        }
        elseif ($n->tagName === 'div' && strpos((string)$n->getAttribute('class'), 'ipo-editorial-review-badge') !== false) $kill[] = $n;
    }
    foreach ($xp->query('//*[contains(@class,"ipo-editorial-review-badge")]') as $n) $kill[] = $n;
    foreach ($xp->query('//p[contains(., "Suitable For:")][not(.//script)]') as $n) $kill[] = $n;
    // placeholder peer tables
    foreach ($xp->query('//table') as $tb) {
        if (!preg_match('/ending verification|Peer [A-Z]\b|Sector (?:SME )?Peers|Comparable [A-Za-z\/ ]*Peer/i', $tb->textContent)) continue;
        $t = $top($tb); if (!$t) continue;
        $kill[] = $t;
        $p = $t->previousSibling; while ($p && !($p instanceof DOMElement)) $p = $p->previousSibling;
        if ($p && ($p->tagName === 'p' && preg_match('/peer|valuation|comparable/i', $txt($p)) && strlen($txt($p)) < 500)) {
            $kill[] = $p;
            $pp = $p->previousSibling; while ($pp && !($pp instanceof DOMElement)) $pp = $pp->previousSibling;
            if ($pp && preg_match('/^h[2-4]$/', $pp->tagName) && preg_match('/peer|valuation/i', $txt($pp))) $kill[] = $pp;
        } elseif ($p && preg_match('/^h[2-4]$/', $p->tagName) && preg_match('/peer|valuation/i', $txt($p))) $kill[] = $p;
        $nx = $t->nextSibling; while ($nx && !($nx instanceof DOMElement)) $nx = $nx->nextSibling;
        if ($nx && $nx->tagName === 'p' && stripos($txt($nx), 'Peer valuation data sourced') !== false) $kill[] = $nx;
    }
    foreach ($kill as $k) { if ($k->parentNode) $k->parentNode->removeChild($k); }
    // schema inside the post
    foreach ($xp->query('//script[@type="application/ld+json"]') as $sc) {
        $clean = ipobf_clean_jsonld($sc->textContent);
        while ($sc->firstChild) $sc->removeChild($sc->firstChild);
        $sc->appendChild($doc->createTextNode($clean));
    }
    $out = '';
    foreach ($root->childNodes as $c) $out .= $doc->saveHTML($c);
    return ipobf_clean_text_html($out);
}
function ipobf_clean_text_html($h) {
    $h = preg_replace('/Should (?:retail |HNI )?investors apply for (.+?)\?/i', 'What should investors check before applying for $1?', $h);
    $h = preg_replace('/Should investors (buy|sell|hold) ([^?<]+)\?/i', 'What should investors know about $2?', $h);
    $h = str_ireplace(['Peer evaluation data pending verification', 'Peer comparison data pending verification', 'Pending verification'], 'Not disclosed', $h);
    return str_replace('Sources cross-checked for this article:', 'Sources referenced:', $h);
}
add_filter('the_content', 'ipobf_dom_clean', 1000);
add_filter('the_content', 'ipobf_clean', 999);
add_filter('the_content_feed', 'ipobf_clean', 999);

// llms.txt / llms-full.txt: serve a cleaned copy before the theme does (the theme clears all output buffers)
function ipobf_llms_text($t) {
    $t = preg_replace('#^- 7-Source Fact-Checking Framework:.*$#mi', '- Sources: exchange disclosures and SEBI filings are linked where available. GMP is an unofficial market estimate.', $t);
    $t = preg_replace('#^.*(?:7-Source|seven-source|7 primary (?:institutional )?sources).*$\n?#mi', '', $t);
    $t = str_replace(['InvestorGain (unofficial grey-market tracker)'], ['IPO Bulletin GMP (unofficial)'], $t);
    return function_exists('ipobf_depersonalize') ? ipobf_depersonalize($t) : $t;
}
add_action('init', function () {
    $path = strtok($_SERVER['REQUEST_URI'] ?? '', '?');
    $name = (substr($path, -14) === '/llms-full.txt') ? 'llms-full.txt' : ((substr($path, -9) === '/llms.txt') ? 'llms.txt' : '');
    if (!$name) return;
    $file = get_template_directory() . '/assets/' . $name;
    if (!file_exists($file)) return;
    while (ob_get_level()) ob_end_clean();
    status_header(200);
    header('Content-Type: text/markdown; charset=utf-8');
    header('X-Robots-Tag: noindex, follow');
    header('Cache-Control: public, max-age=3600');
    echo ipobf_llms_text(file_get_contents($file));
    exit;
}, 0);

// Whole-page pass for theme-generated parts (badges, widgets, GMP tables, page-level schema, meta text)
add_action('init', function () {
    if (is_admin() || wp_doing_ajax() || (function_exists('wp_doing_cron') && wp_doing_cron())) return;
    $uri = $_SERVER['REQUEST_URI'] ?? '';
    if (strpos($uri, '/wp-json/') !== false || strpos($uri, 'rest_route=') !== false) return;
    ob_start(function ($buf) {
        if (stripos($buf, '<html') === false) return $buf;               // only full HTML pages
        $buf = ipobf_depersonalize($buf);
        $buf = ipobf_clean($buf);
        $buf = ipobf_clean_jsonld_in_html($buf);
        $buf = str_replace(['Verified across Chittorgarh', 'deliver verified street consensus', 'cross-verified Grey Market Premiums'],
                           ['Compared across Chittorgarh', 'show the street range', 'Grey Market Premiums'], $buf);
        return ipobf_clean_text_html(ipobf_depersonalize($buf));
    });
}, 1);

// Welcome / alert emails: drop the "7-Source Verification Standard" box
add_filter('wp_mail', function ($args) {
    if (!empty($args['message']) && is_string($args['message']) && stripos($args['message'], '7-Source') !== false) {
        $args['message'] = preg_replace('#<div[^>]*>\s*<div[^>]*>\s*Our 7-Source Verification Standard\s*</div>.*?</div>\s*</div>#si', '', $args['message']);
        $args['message'] = str_ireplace('Our 7-Source Verification Standard', 'Our sources', $args['message']);
    }
    return $args;
});

/* ---------- 8: hide off-topic pages ---------- */
function ipobf_hidden_slugs() { return ['cryptocurrencies', 'global-indices']; }
add_filter('wp_nav_menu_objects', function ($items) {
    return array_values(array_filter($items, function ($it) {
        foreach (ipobf_hidden_slugs() as $s) if (strpos((string)$it->url, '/' . $s) !== false) return false;
        return true;
    }));
});
add_filter('wp_robots', function ($r) {
    if (is_page(ipobf_hidden_slugs())) { $r['noindex'] = true; $r['follow'] = true; }
    return $r;
});
add_filter('wp_sitemaps_posts_query_args', function ($args, $type) {
    if ($type === 'page') {
        $ids = [];
        foreach (ipobf_hidden_slugs() as $s) { $p = get_page_by_path($s); if ($p) $ids[] = $p->ID; }
        if ($ids) $args['post__not_in'] = array_merge($args['post__not_in'] ?? [], $ids);
    }
    return $args;
}, 10, 2);

/* ---------- 6: unpublish the 20 demo IPO pages (drafts, not deleted) ---------- */
function ipobf_unpublish_demo() {
    $ids = get_posts(['post_type' => 'ipo', 'post_status' => 'publish', 'numberposts' => 200, 'fields' => 'ids']);
    $done = 0;
    foreach ($ids as $id) {
        $slug = get_post_field('post_name', $id);
        if (preg_match('#^(apex-solar|ntpc-green-energy|ather-energy-limited|tata-capital-limited)#', $slug)) {
            wp_update_post(['ID' => $id, 'post_status' => 'draft']);
            $done++;
        }
    }
    update_option('ipobf_demo_unpublished', $done, false);
}
register_activation_hook(__FILE__, 'ipobf_unpublish_demo');

/* ---------- status line on the Plugins page ---------- */
add_filter('plugin_row_meta', function ($links, $file) {
    if ($file === plugin_basename(__FILE__)) $links[] = 'Demo IPO pages unpublished: ' . (int)get_option('ipobf_demo_unpublished', 0);
    return $links;
}, 10, 2);


/* ---------- 1.2: legal & compliance block (IT Rules 2021 / DPDP Act / SEBI) ---------- */
function ipobf_legal() {
    return wp_parse_args(get_option('ipobf_legal', []), [
        'entity' => 'IPO Bulletin', 'address' => '', 'go_name' => '', 'go_email' => '', 'go_phone' => '',
        'pages' => 'privacy-policy,terms-and-conditions,disclaimer,contact-us,risk-disclosure,refund-and-cancellation-policy',
    ]);
}
add_action('admin_menu', function () {
    add_options_page('IPO Bulletin Legal Details', 'Legal Details', 'manage_options', 'ipobf-legal', 'ipobf_legal_page');
});
function ipobf_legal_page() {
    if (!current_user_can('manage_options')) return;
    $L = ipobf_legal(); $msg = '';
    if (isset($_POST['ipobf_legal_save']) && check_admin_referer('ipobf_legal')) {
        $L = [
            'entity'   => sanitize_text_field(wp_unslash($_POST['entity'] ?? '')),
            'address'  => sanitize_textarea_field(wp_unslash($_POST['address'] ?? '')),
            'go_name'  => sanitize_text_field(wp_unslash($_POST['go_name'] ?? '')),
            'go_email' => sanitize_email(wp_unslash($_POST['go_email'] ?? '')),
            'go_phone' => sanitize_text_field(wp_unslash($_POST['go_phone'] ?? '')),
            'pages'    => sanitize_text_field(wp_unslash($_POST['pages'] ?? '')),
        ];
        update_option('ipobf_legal', $L, false);
        if (function_exists('do_action')) do_action('litespeed_purge_all');
        $msg = 'Saved. The block now shows on the listed pages.';
    }
    $f = function ($k, $label, $help = '', $area = false) use ($L) {
        echo '<tr><th><label for="' . esc_attr($k) . '">' . esc_html($label) . '</label></th><td>';
        echo $area ? '<textarea class="large-text" rows="3" id="' . esc_attr($k) . '" name="' . esc_attr($k) . '">' . esc_textarea($L[$k]) . '</textarea>'
                   : '<input class="regular-text" id="' . esc_attr($k) . '" name="' . esc_attr($k) . '" value="' . esc_attr($L[$k]) . '">';
        if ($help) echo '<p class="description">' . esc_html($help) . '</p>';
        echo '</td></tr>';
    };
    echo '<div class="wrap"><h1>Legal Details</h1>';
    if ($msg) echo '<div class="notice notice-success"><p>' . esc_html($msg) . '</p></div>';
    echo '<p>These details are shown in a "Legal &amp; Grievance" box on the pages listed below. The Grievance Officer part appears only when both name and email are filled.</p><form method="post">';
    wp_nonce_field('ipobf_legal');
    echo '<table class="form-table">';
    $f('entity', 'Legal name of the business', 'For example: IPO Bulletin (Proprietor: Full Name). This is the name on your Udyam certificate.');
    $f('address', 'Registered address', 'The address on your Udyam certificate.', true);
    $f('go_name', 'Grievance Officer name', 'A real person who answers complaints (required by the IT Rules 2021 and the DPDP Act).');
    $f('go_email', 'Grievance Officer email');
    $f('go_phone', 'Grievance Officer phone (optional)');
    $f('pages', 'Show on these pages (slugs, comma separated)');
    echo '</table><p><button class="button button-primary" name="ipobf_legal_save" value="1">Save</button></p></form></div>';
}
function ipobf_legal_block() {
    $L = ipobf_legal();
    $h = '<div id="grievance" class="ipobf-legal" style="margin:28px 0;padding:18px 20px;border:1px solid rgba(128,128,128,.3);border-radius:10px">';
    $h .= '<h2 style="margin-top:0">Legal &amp; Grievance Information</h2>';
    $h .= '<p><strong>Operated by:</strong> ' . esc_html($L['entity'] ?: 'IPO Bulletin') . ($L['address'] ? '<br>' . nl2br(esc_html($L['address'])) : '') . '</p>';
    $h .= '<p><strong>Not investment advice.</strong> IPO Bulletin is not registered with SEBI as an Investment Adviser or Research Analyst. '
        . 'Content on this website is for information and education only and is not a recommendation to buy, sell or apply for any security. '
        . 'Grey Market Premium (GMP) figures are unofficial, unregulated estimates. Please read the offer document (RHP) and consult a SEBI-registered adviser before investing.</p>';
    $h .= '<p><strong>Affiliate disclosure.</strong> Some "Apply" links go to stock brokers. If you open an account through them, IPO Bulletin may earn a referral fee at no extra cost to you. This does not change the data we show.</p>';
    if ($L['go_name'] && $L['go_email']) {
        $h .= '<p><strong>Grievance Officer</strong> (Information Technology Rules, 2021 and Digital Personal Data Protection Act, 2023):<br>'
            . esc_html($L['go_name']) . '<br>Email: <a href="mailto:' . esc_attr($L['go_email']) . '">' . esc_html($L['go_email']) . '</a>'
            . ($L['go_phone'] ? '<br>Phone: ' . esc_html($L['go_phone']) : '') . '<br>'
            . 'We acknowledge complaints within 24 hours and resolve them within 15 days of receipt. '
            . 'For questions about your personal data, or to withdraw consent, update or delete your data, write to the Grievance Officer.</p>';
    }
    return $h . '</div>';
}
add_filter('the_content', function ($c) {
    if (!is_singular('page') || !in_the_loop() || !is_main_query()) return $c;
    $slugs = array_filter(array_map('trim', explode(',', ipobf_legal()['pages'])));
    if (!$slugs || !is_page($slugs)) return $c;
    return $c . ipobf_legal_block();
}, 1001);


/* ---------- 1.3: publish as "Team IPO Bulletin" (no personal names) ---------- */
function ipobf_brand() { return 'Team IPO Bulletin'; }
function ipobf_depersonalize($s) {
    if (!is_string($s) || $s === '' || (stripos($s, 'raj') === false)) return $s;
    $about = home_url('/about-us/');
    $pairs = [
        // role lines
        'Raj Verma — Founder &amp; Lead Financial Editor' => ipobf_brand(),
        'Raj Verma — Founder & Lead Financial Editor' => ipobf_brand(),
        'Raj Verma — Founder & Lead Financial Editor' => ipobf_brand(),
        'Direct executive line to Raj Verma (Editor-in-Chief).' => 'Write to the IPO Bulletin editorial team.',
        'Raj Verma (Editor-in-Chief)' => 'the IPO Bulletin editorial team',
        'led by Founder &amp; Lead Financial Editor <strong>Raj Verma</strong>' => 'run by <strong>' . ipobf_brand() . '</strong>',
        'led by Founder &amp; Lead Financial Editor Raj Verma' => 'run by ' . ipobf_brand(),
        'led by Founder & Lead Financial Editor Raj Verma' => 'run by ' . ipobf_brand(),
        'Research is led by Founder & Lead Financial Editor Raj Verma along with' => 'Research is done by ' . ipobf_brand() . ' with',
        'under the leadership of Raj Verma' => 'run by ' . ipobf_brand(),
        'Led by **Raj Verma**, Founder & Lead Financial Editor' => ipobf_brand(),
        '**Editor-in-Chief & Founder**: Raj Verma' => '**Editorial team**: ' . ipobf_brand(),
        'Founder &amp; Publisher' => 'Editorial Team', 'Founder & Publisher' => 'Editorial Team',
        'Founder &amp; Lead Financial Editor' => 'Editorial Team', 'Founder & Lead Financial Editor' => 'Editorial Team',
        'Raj oversees' => 'The team oversees',
        'raj@ipobulletin.com' => 'compliance@ipobulletin.com',
        'Raj Verma' => ipobf_brand(),
        'Raj K Verma' => ipobf_brand(),
    ];
    $s = strtr($s, $pairs);
    // schema: the author is an organisation, not a person; drop the author photo (it is derived from a personal email)
    $s = preg_replace('#"@type":\s*"Person",(\s*)"@id":\s*"(https:\\\\?/\\\\?/ipobulletin\.com\\\\?/about-us\\\\?/\#author)"#', '"@type":"Organization",$1"@id":"$2"', $s);
    $s = preg_replace('#,\s*"image":\s*\{\s*"@type":\s*"ImageObject",\s*"@id":\s*"https:\\\\?/\\\\?/ipobulletin\.com\\\\?/about-us\\\\?/\#authorImage"[^}]*\}#', '', $s);
    return $s;
}
add_filter('the_author', function () { return ipobf_brand(); }, 99);
add_filter('get_the_author_display_name', function () { return ipobf_brand(); }, 99);
add_filter('get_the_author_nickname', function () { return ipobf_brand(); }, 99);
add_filter('the_content', 'ipobf_depersonalize', 1002);
add_filter('the_content_feed', 'ipobf_depersonalize', 1002);
add_filter('the_excerpt', 'ipobf_depersonalize', 1002);
add_filter('oembed_response_data', function ($d) { $d['author_name'] = ipobf_brand(); $d['author_url'] = home_url('/author/raj-verma/'); return $d; }, 99);
// Author archives: keep /author/raj-verma/ accessible for Google trust signals.
// Block user enumeration (?author=N) and redirect any other author archive to /author/raj-verma/.
add_action('init', function () {
    if (is_admin()) {
        return;
    }
    if (isset($_GET['author'])) {
        wp_redirect(home_url('/author/raj-verma/'), 301);
        exit;
    }
    $path = trim((string) wp_parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH), '/');
    if ($path === 'author') {
        wp_redirect(home_url('/author/raj-verma/'), 301);
        exit;
    }
    if (0 === strpos($path, 'author/')) {
        if ('author/raj-verma' === $path || 0 === strpos($path, 'author/raj-verma/')) {
            return;
        }
        wp_redirect(home_url('/author/raj-verma/'), 301);
        exit;
    }
}, 0);
// don't publish the user list (names and usernames) to the public REST API
add_filter('rest_endpoints', function ($eps) {
    if (!is_user_logged_in()) { unset($eps['/wp/v2/users'], $eps['/wp/v2/users/(?P<id>[\d]+)']); }
    return $eps;
});
add_filter('wp_sitemaps_add_provider', function ($p, $name) { return $name === 'users' ? false : $p; }, 10, 2);

/* ---------- v1.4: security hardening ---------- */
// no theme/plugin code editor inside wp-admin (a stolen admin login can't inject PHP from the browser)
if (!defined('DISALLOW_FILE_EDIT')) define('DISALLOW_FILE_EDIT', true);
// XML-RPC is a common brute-force target; the pipeline and the WordPress app use the REST API
add_filter('xmlrpc_enabled', '__return_false');
add_filter('xmlrpc_methods', function () { return []; });
add_filter('wp_headers', function ($h) { unset($h['X-Pingback']); return $h; });
// don't advertise the WordPress version
remove_action('wp_head', 'wp_generator');
add_filter('the_generator', '__return_empty_string');
// one generic login error (don't reveal whether the username exists)
add_filter('login_errors', function () { return 'Login failed. Please check your details and try again.'; });
// browser security headers on public pages
add_action('send_headers', function () {
    if (is_admin() || headers_sent()) return;
    if (is_ssl()) header('Strict-Transport-Security: max-age=31536000');
    header('X-Content-Type-Options: nosniff');
    header('X-Frame-Options: SAMEORIGIN');
    header('Referrer-Policy: strict-origin-when-cross-origin');
    header('Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()');
});

/* ---------- v1.5: image credit + licence info for Google Images ---------- */
// Adds an ImageObject (schema.org) for each post's featured image with creator, credit,
// copyright and licence links. Google Images can show "Credit" and "Licensable" from this.
function ipobf_license_url() { return home_url('/content-license/'); }
add_action('wp_head', function () {
    if (!is_singular('post')) return;
    $id = get_post_thumbnail_id();
    if (!$id) return;
    $src = wp_get_attachment_image_src($id, 'full');
    if (!$src) return;
    $org = ['@type' => 'Organization', 'name' => 'IPO Bulletin', 'url' => home_url('/')];
    $data = [
        '@context' => 'https://schema.org',
        '@type' => 'ImageObject',
        'contentUrl' => $src[0],
        'url' => $src[0],
        'width' => (int) $src[1],
        'height' => (int) $src[2],
        'caption' => wp_strip_all_tags(wp_get_attachment_caption($id) ?: get_the_title()),
        'creator' => $org,
        'creditText' => 'IPO Bulletin (ipobulletin.com)',
        'copyrightHolder' => $org,
        'copyrightNotice' => '(c) IPO Bulletin, ipobulletin.com. Reuse allowed only with credit and a link to the source article.',
        'license' => ipobf_license_url(),
        'acquireLicensePage' => ipobf_license_url(),
    ];
    echo "\n<script type=\"application/ld+json\" class=\"ipobf-image-license\">" . wp_json_encode($data, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . "</script>\n";
}, 20);
// A short credit line under every post, with the source link people should use when quoting us.
add_filter('the_content', function ($c) {
    if (!is_singular('post') || !in_the_loop() || !is_main_query()) return $c;
    $link = esc_url(get_permalink());
    return $c . '<p class="ipobf-reuse-note" style="font-size:.8rem;opacity:.75;margin-top:18px">'
        . 'Reusing this article or its images? Credit <strong>IPO Bulletin</strong> and link to '
        . '<a href="' . $link . '">' . $link . '</a>. <a href="' . esc_url(ipobf_license_url()) . '">Content licence</a>.</p>';
}, 1003);

/* ---------- v1.6: footer navigation (theme footer is hard-coded, so we rewrite its link lists) ---------- */
function ipobf_footer_links() {
    $u = function ($p) { return esc_url(home_url($p)); };
    $li = function ($href, $label) { return '<li><a href="' . $href . '">' . esc_html($label) . '</a></li>'; };
    return [
        'Track' => implode('', [
            $li($u('/gmp-updates/'), 'Live GMP'),
            $li($u('/upcoming-ipos/'), 'Upcoming IPOs'),
            $li($u('/ipo-calendar/'), 'IPO Calendar'),
            $li($u('/open-ipos/'), 'Subscription Status'),
            $li($u('/check-allotment/'), 'Check Allotment'),
            $li($u('/listed-ipos/'), 'Listings'),
            $li($u('/listing-performance/'), 'Listing Performance'),
            $li($u('/financial-results/'), 'Results'),
        ]),
        'Company' => implode('', [
            $li($u('/about-us/'), 'About Us'),
            $li($u('/contact-us/'), 'Contact Us'),
            $li($u('/market-data/'), 'Market Data'),
            $li($u('/corrections-policy/'), 'Corrections Policy'),
        ]),
        'Legal' => implode('', [
            $li($u('/privacy-policy/'), 'Privacy Policy'),
            $li($u('/terms-and-conditions/'), 'Terms and Conditions'),
            $li($u('/disclaimer/'), 'Disclaimer'),
            $li($u('/risk-disclosure/'), 'Risk Disclosure'),
            $li($u('/content-license/'), 'Content Licence & Reuse'),
            $li($u('/privacy-policy/#grievance'), 'Grievance Redressal'),
            $li($u('/refund-and-cancellation-policy/'), 'Refund and Cancellation Policy'),
        ]),
    ];
}
function ipobf_rewrite_footer($html) {
    $fs = strpos($html, '<footer class="site-footer"');
    if ($fs === false) return $html;
    $fe = strpos($html, '</footer>', $fs);
    if ($fe === false) return $html;
    $footer = substr($html, $fs, $fe - $fs);
    foreach (ipobf_footer_links() as $heading => $items) {
        $footer = preg_replace('#(<h2>' . preg_quote($heading, '#') . '</h2>\s*<ul>).*?(</ul>)#s', '$1' . $items . '$2', $footer, 1);
    }
    if (strpos($footer, 'grievance@ipobulletin.com') === false) {
        $footer = preg_replace('#(<span><strong>Regulatory Compliance:</strong>.*?</span>)#s',
            '$1' . "\n      " . '<span><strong>Grievance Officer:</strong> <a href="mailto:grievance@ipobulletin.com" style="color: inherit; text-decoration: underline;">grievance@ipobulletin.com</a></span>', $footer, 1);
    }
    return substr($html, 0, $fs) . $footer . substr($html, $fe);
}
add_action('template_redirect', function () {
    if (is_admin() || wp_doing_ajax() || is_feed() || (defined('REST_REQUEST') && REST_REQUEST)) return;
    ob_start('ipobf_rewrite_footer');
}, 1);

/* v1.8.1 — one Google tag only. The theme prints its own GA4 snippet in addition to Site Kit's,
   so every page loaded gtag.js twice and logged-in admin visits were tracked. Drop the theme copy
   when Site Kit's tag is on the page, and always for logged-in users. */
function ipobf_strip_theme_ga($html) {
    if (stripos($html, '<html') === false) return $html;
    $sitekit = (strpos($html, 'Google tag (gtag.js) snippet added by Site Kit') !== false)
            || (strpos($html, 'googlesitekit') !== false && strpos($html, "gtag/js?id=GT-") !== false);
    if (!$sitekit && !is_user_logged_in()) return $html;
    return preg_replace('#\s*<!-- Google Analytics 4 \(IPO Bulletin\) -->\s*<script async src="https://www\.googletagmanager\.com/gtag/js\?id=G-[A-Z0-9]+"></script>\s*<script>.*?</script>#s', '', $html, 1);
}
add_action('template_redirect', function () {
    if (is_admin() || wp_doing_ajax() || is_feed() || (defined('REST_REQUEST') && REST_REQUEST)) return;
    ob_start('ipobf_strip_theme_ga');
}, 2);

/* v1.7 — keep the 10-item primary menu on one line at every desktop width */
add_action('wp_head', function () {
    if (is_admin()) return;
    echo "<style id=\"ipobf-nav-fit\">"
       . "#menu-primary-navigation{gap:18px}#menu-primary-navigation a{white-space:nowrap}"
       . "@media (max-width:1400px){.site-search{width:130px!important;min-width:0!important;flex:0 0 130px!important}.site-search input{width:100%!important;min-width:0!important}}"
       . "@media (min-width:881px) and (max-width:1240px){.site-search{display:none!important}#menu-primary-navigation{gap:13px}#menu-primary-navigation a{font-size:13.5px}}"
       . "@media (min-width:881px) and (max-width:1060px){#menu-primary-navigation>li:first-child{display:none}}"
       . "@media (min-width:881px) and (max-width:960px){#menu-primary-navigation{gap:10px}}"
       . "</style>\n";
}, 50);

/* v1.8.3 — one sender only. The theme still stamps "IPO BULLETIN <alerts@ipobulletin.com>" on outgoing mail
   after WP Mail SMTP has set news@, so force the sender as the very last step before sending. */
add_action('phpmailer_init', function ($m) {
    try { $m->setFrom('news@ipobulletin.com', 'IPO Bulletin', false); } catch (\Exception $e) {}
    $m->Sender = 'news@ipobulletin.com';
    $rt = method_exists($m, 'getReplyToAddresses') ? $m->getReplyToAddresses() : [];
    if (isset($rt['alerts@ipobulletin.com'])) {
        $keep = $rt; unset($keep['alerts@ipobulletin.com']);
        $m->clearReplyTos();
        foreach ($keep as $addr => $pair) $m->addReplyTo($addr, $pair[1] ?? '');
        if (!isset($keep['contact@ipobulletin.com'])) $m->addReplyTo('contact@ipobulletin.com', 'IPO Bulletin');
    }
}, PHP_INT_MAX);
add_filter('wp_mail_from', function () { return 'news@ipobulletin.com'; }, PHP_INT_MAX);
add_filter('wp_mail_from_name', function () { return 'IPO Bulletin'; }, PHP_INT_MAX);

/* v1.8.4 — one welcome email only. The theme still sends its legacy "You are subscribed to Daily IPO Alerts"
   confirmation alongside the ipob-mail welcome; it duplicates it and carries retired claims (personal byline,
   competitor "cross-verification", office cities). Stop that one message; everything else is cleaned below. */
function ipobf_is_legacy_theme_mail($atts) {
    $subj = isset($atts['subject']) ? (string) $atts['subject'] : '';
    return stripos($subj, 'You are subscribed to Daily IPO Alerts') !== false;
}
add_filter('pre_wp_mail', function ($return, $atts) {
    if ($return === null && ipobf_is_legacy_theme_mail($atts)) return true;   // treated as sent; nothing goes out
    return $return;
}, 10, 2);

// Safety net for any other legacy mail: no personal byline, no alerts@ reply address.
add_filter('wp_mail', function ($args) {
    if (!empty($args['message']) && is_string($args['message'])) {
        $m = ipobf_depersonalize($args['message']);
        $m = preg_replace('#Raj\s+Verma#i', 'Team IPO Bulletin', $m);
        $m = str_ireplace(['Founder &amp; Lead Financial Editor', 'Founder & Lead Financial Editor'], 'Editorial Team', $m);
        $args['message'] = $m;
    }
    if (!empty($args['headers'])) {
        $h = $args['headers'];
        $fix = function ($line) { return preg_match('/^\s*reply-to\s*:.*alerts@ipobulletin\.com/i', $line) ? 'Reply-To: IPO Bulletin <contact@ipobulletin.com>' : $line; };
        $args['headers'] = is_array($h) ? array_map($fix, $h) : implode("\n", array_map($fix, preg_split('/\r?\n/', (string) $h)));
    }
    return $args;
}, PHP_INT_MAX);

/* v1.8.5 — IndexNow: tell Bing / Yandex / Seznam / Naver (and Bing-powered Yahoo, DuckDuckGo, ChatGPT search)
   about new and updated posts within minutes. The key is public by design: it only proves we own the site. */
define('IPOBF_INDEXNOW_KEY', '49e59f336647879af099e61cafc2a53d');

// Serve the key file at https://ipobulletin.com/<key>.txt
add_action('init', function () {
    $path = strtok($_SERVER['REQUEST_URI'] ?? '', '?');
    if ($path !== '/' . IPOBF_INDEXNOW_KEY . '.txt') return;
    status_header(200);
    header('Content-Type: text/plain; charset=utf-8');
    header('X-Robots-Tag: noindex');
    echo IPOBF_INDEXNOW_KEY;
    exit;
}, 0);

function ipobf_indexnow_ping(array $urls) {
    $urls = array_values(array_unique(array_filter($urls)));
    if (!$urls) return;
    $host = wp_parse_url(home_url('/'), PHP_URL_HOST);
    wp_remote_post('https://api.indexnow.org/indexnow', [
        'timeout'  => 5,
        'blocking' => false,
        'headers'  => ['Content-Type' => 'application/json; charset=utf-8'],
        'body'     => wp_json_encode([
            'host'        => $host,
            'key'         => IPOBF_INDEXNOW_KEY,
            'keyLocation' => home_url('/' . IPOBF_INDEXNOW_KEY . '.txt'),
            'urlList'     => array_slice($urls, 0, 100),
        ]),
    ]);
}

// Ping when a post is published or a published post is updated (max once per URL per 10 minutes).
add_action('transition_post_status', function ($new, $old, $post) {
    if ($new !== 'publish' || !($post instanceof WP_Post)) return;
    if (!in_array($post->post_type, ['post', 'page'], true)) return;
    if (wp_is_post_revision($post) || wp_is_post_autosave($post)) return;
    $url = get_permalink($post);
    if (!$url) return;
    $tk = 'ipobf_inx_' . md5($url);
    if (get_transient($tk)) return;
    set_transient($tk, 1, 10 * MINUTE_IN_SECONDS);
    $urls = [$url];
    // Also nudge the IPO hub page(s) linked to this post, since they list its latest posts.
    $terms = taxonomy_exists('ipob_ipo') ? wp_get_post_terms($post->ID, 'ipob_ipo') : [];
    if (!is_wp_error($terms)) foreach ($terms as $t) { $l = get_term_link($t); if (!is_wp_error($l)) $urls[] = $l; }
    ipobf_indexnow_ping($urls);
}, 20, 3);

/* ------------------------------------------------------------------
 * 1.8.6 — (a) merge duplicate FAQPage JSON-LD blocks into one per page
 *          (each IPO card printed its own FAQPage; Google allows one).
 *         (b) IPO card range buttons: disable 10D/30D/90D until the stock
 *          has that many trading days since listing, so cards never show
 *          a "since listing" figure labelled as a 30-day or 90-day return.
 * ------------------------------------------------------------------ */
add_action('template_redirect', function () {
    if (is_admin() || wp_doing_ajax() || (defined('REST_REQUEST') && REST_REQUEST) || is_feed()) return;
    ob_start('ipobf_merge_faq_jsonld');
}, 3);

function ipobf_merge_faq_jsonld($html) {
    if (!is_string($html) || substr_count($html, 'FAQPage') < 2) return $html;
    if (!preg_match_all('#<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>#is', $html, $m, PREG_OFFSET_CAPTURE)) return $html;
    $faq = []; // [ [full, offset, data] ]
    foreach ($m[0] as $i => $full) {
        $data = json_decode(trim($m[1][$i][0]), true);
        if (is_array($data) && isset($data['@type']) && $data['@type'] === 'FAQPage' && !empty($data['mainEntity']) && is_array($data['mainEntity'])) {
            $faq[] = [$full[0], $data];
        }
    }
    if (count($faq) < 2) return $html;
    $seen = []; $entities = [];
    foreach ($faq as $f) {
        foreach ($f[1]['mainEntity'] as $q) {
            $k = is_array($q) && isset($q['name']) ? strtolower(trim($q['name'])) : md5(wp_json_encode($q));
            if (isset($seen[$k])) continue;
            $seen[$k] = 1; $entities[] = $q;
        }
    }
    $merged = ['@context' => 'https://schema.org', '@type' => 'FAQPage', 'mainEntity' => $entities];
    $first = true;
    foreach ($faq as $f) {
        $pos = strpos($html, $f[0]);
        if ($pos === false) continue;
        $rep = $first ? '<script type="application/ld+json">' . wp_json_encode($merged, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE) . '</script>' : '';
        $html = substr_replace($html, $rep, $pos, strlen($f[0]));
        $first = false;
    }
    return $html;
}

add_action('wp_footer', function () {
    if (is_admin()) return; ?>
<style>.ipo-range-toggle .range-btn.ipobf-na{opacity:.45;cursor:not-allowed}.ipobf-na-note{display:block;font-size:12px;opacity:.75;margin-top:4px}</style>
<script>
(function(){
  var cards=document.querySelectorAll('.ipo-card'); if(!cards.length) return;
  var MON={jan:0,feb:1,mar:2,apr:3,may:4,jun:5,jul:6,aug:7,sep:8,oct:9,nov:10,dec:11};
  function listDate(card){
    var t=card.textContent.replace(/\s+/g,' '), m=t.match(/Listing date:\s*(\d{1,2})\s+([A-Za-z]{3})/)||t.match(/Listed\s+(\d{1,2})\s+([A-Za-z]{3})/);
    if(!m) return null; var mo=MON[m[2].toLowerCase()]; if(mo===undefined) return null;
    var now=new Date(), d=new Date(now.getFullYear(),mo,parseInt(m[1],10));
    if(d>now) d.setFullYear(d.getFullYear()-1); return d;
  }
  function tradingDays(from){ // weekdays from listing day to today, inclusive
    var n=0, d=new Date(from), end=new Date(); end.setHours(0,0,0,0); d.setHours(0,0,0,0);
    while(d<=end){ var w=d.getDay(); if(w!==0&&w!==6) n++; d.setDate(d.getDate()+1); } return n;
  }
  cards.forEach(function(card){
    var ld=listDate(card); if(!ld) return; var td=tradingDays(ld);
    card.querySelectorAll('.range-btn').forEach(function(b){
      var n=parseInt((b.getAttribute('data-range')||'').replace(/\D/g,''),10);
      if(!n||n<=1||td>=n) return;
      b.classList.add('ipobf-na'); b.setAttribute('aria-disabled','true');
      b.title='Available after '+n+' trading days ('+td+' so far)';
      b.addEventListener('click',function(e){
        e.stopImmediatePropagation(); e.preventDefault();
        var res=card.querySelector('.ipo-range-result'); if(!res) return;
        var note=res.querySelector('.ipobf-na-note');
        if(!note){note=document.createElement('span');note.className='ipobf-na-note';res.appendChild(note);}
        note.textContent=n+'-day change available after '+n+' trading days (listed '+td+' trading day'+(td===1?'':'s')+' ago).';
      },true);
    });
  });
})();
</script>
<?php }, 99);

/* 1.8.7: when no IPO is open, the "Open IPOs" tab no longer duplicates "Recently listed IPOs".
   It shows a clear empty state, the next IPOs from the Upcoming tab, and buttons to the other tabs. */
add_action('wp_footer', function () {
	if (is_admin()) return; ?>
<style id="ipobf-open-empty-css">.ipobf-open-empty{padding:22px 4px}.ipobf-oe-title{font-size:1.15rem;font-weight:700;margin:0 0 6px}.ipobf-oe-sub{opacity:.75;margin:10px 0 8px}.ipobf-oe-list{list-style:none;margin:0 0 16px;padding:0;display:grid;gap:8px}.ipobf-oe-list li{display:flex;flex-wrap:wrap;gap:12px;align-items:baseline;padding:10px 14px;border:1px solid rgba(255,255,255,.12);border-radius:10px}.ipobf-oe-name{font-weight:600;flex:1 1 220px}.ipobf-oe-date{color:#f5b301;font-weight:600}.ipobf-oe-size{opacity:.8}.ipobf-oe-actions{display:flex;flex-wrap:wrap;gap:10px}.ipobf-oe-btn{background:#f5b301;color:#111;border:0;border-radius:8px;padding:9px 16px;font-weight:600;cursor:pointer}.ipobf-oe-ghost{background:transparent;color:inherit;border:1px solid rgba(255,255,255,.3)}html[data-theme=light] .ipobf-oe-list li{border-color:rgba(0,0,0,.12)}html[data-theme=light] .ipobf-oe-ghost{border-color:rgba(0,0,0,.3)}</style>
<script id="ipobf-open-empty-js">
(function(){
  function run(){
    var open=document.getElementById('ipo-tab-panel-open');
    if(!open||open.getAttribute('data-ipobf-empty')) return;
    var note=open.querySelector('.pulse-note');
    if(!note||!/No IPOs are currently open/i.test(note.textContent)) return;
    open.setAttribute('data-ipobf-empty','1');
    var rows=[];
    var up=document.getElementById('ipo-tab-panel-upcoming');
    if(up){
      up.querySelectorAll('table tbody tr').forEach(function(tr){
        if(tr.cells.length<2) return;
        var name=(tr.cells[0].getAttribute('data-company')||tr.cells[0].textContent).replace(/📰/g,'').trim();
        var date=tr.cells[1].textContent.trim();
        var size=tr.cells[2]?tr.cells[2].textContent.trim():'';
        if(name&&rows.length<6) rows.push({n:name,d:date,s:size});
      });
    }
    var esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});};
    var h='<div class="ipobf-open-empty"><p class="ipobf-oe-title">No IPOs are open for subscription right now.</p>';
    if(rows.length){
      h+='<p class="ipobf-oe-sub">Opening next:</p><ul class="ipobf-oe-list">';
      rows.forEach(function(r){h+='<li><span class="ipobf-oe-name">'+esc(r.n)+'</span><span class="ipobf-oe-date">'+esc(r.d)+'</span>'+(r.s?'<span class="ipobf-oe-size">'+esc(r.s)+'</span>':'')+'</li>';});
      h+='</ul>';
    }
    h+='<div class="ipobf-oe-actions"><button type="button" class="ipobf-oe-btn" data-go="upcoming">See the full upcoming IPO calendar</button><button type="button" class="ipobf-oe-btn ipobf-oe-ghost" data-go="listed">Recently listed IPOs</button></div></div>';
    open.innerHTML=h;
    open.addEventListener('click',function(e){
      var b=e.target.closest('[data-go]'); if(!b) return;
      var t=document.getElementById('ipo-tab-btn-'+b.getAttribute('data-go')); if(t) t.click();
    });
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',run); else run();
})();
</script>
<?php }, 100);
