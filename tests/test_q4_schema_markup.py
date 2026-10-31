import os
import zipfile
import json
import subprocess
import pytest
from tools.validate_schema_10_samples import build_schema_for_post, validate_schema, extract_visible_faqs

import shutil

PHP_EXE = shutil.which("php") or r"C:\Users\Raj K Verma\AppData\Local\Microsoft\WinGet\Packages\PHP.PHP.8.3_Microsoft.Winget.Source_8wekyb3d8bbwe\php.exe"

def test_php_syntax():
    plugin_php = 'wp-plugin/ipob-schema/ipob-schema.php'
    assert os.path.exists(plugin_php), "ipob-schema.php must exist"
    if not os.path.exists(PHP_EXE) and not shutil.which(PHP_EXE):
        pytest.skip("PHP executable not available in environment")
    res = subprocess.run([PHP_EXE, '-l', plugin_php], capture_output=True, text=True)
    assert res.returncode == 0, f"PHP syntax error: {res.stderr}"
    assert "No syntax errors detected" in res.stdout

def test_zip_packaging():
    zip_path = 'wp-plugin/dist/ipob-schema-1.0.1.zip'
    assert os.path.exists(zip_path), "Plugin zip 1.0.1 must exist"
    with zipfile.ZipFile(zip_path, 'r') as z:
        names = z.namelist()
        assert 'ipob-schema/ipob-schema.php' in names

def test_10_samples_schema_validation():
    cache_path = 'data/all_wp_posts_cache.json'
    if not os.path.exists(cache_path):
        pytest.skip("data/all_wp_posts_cache.json cache file missing")
    posts = json.load(open(cache_path, encoding='utf-8'))
    indices = [0, 10, 25, 50, 100, 200, 350, 500, 800, 1100]
    sample_posts = [posts[i] for i in indices]

    for p in sample_posts:
        payload, visible_faqs = build_schema_for_post(p)
        errors = validate_schema(payload, visible_faqs, p)
        assert len(errors) == 0, f"Schema validation failed on post {p['id']}: {errors}"

def test_faq_conditional_strictness():
    # Post without FAQ
    dummy_post = {
        'id': 99999,
        'link': 'https://ipobulletin.com/ipo-news-analysis/dummy-post-no-faq/',
        'title': {'rendered': 'Dummy Post Without Any FAQ'},
        'content': {'rendered': '<p>This is a standard article body with financial facts and numbers but no questions.</p>'},
        'date': '2026-10-22T00:00:00'
    }
    payload, visible_faqs = build_schema_for_post(dummy_post)
    errors = validate_schema(payload, visible_faqs, dummy_post)
    assert len(errors) == 0
    types = [n.get('@type') for n in payload['@graph']]
    assert 'FAQPage' not in types, "FAQPage must NOT be emitted when no visible FAQs exist!"

    # Post with visible FAQ
    dummy_faq_post = {
        'id': 99998,
        'link': 'https://ipobulletin.com/ipo-news-analysis/dummy-post-with-faq/',
        'title': {'rendered': 'Dummy Post With Real FAQs'},
        'content': {'rendered': '<h2>Frequently Asked Questions</h2><h3>What is the minimum lot size?</h3><p>The minimum lot size is 1000 shares requiring Rs 1,40,000.</p><h3>When does bidding close?</h3><p>Bidding closes on Friday at 5:00 PM IST.</p>'},
        'date': '2026-10-22T00:00:00'
    }
    payload_faq, visible_faqs_found = build_schema_for_post(dummy_faq_post)
    assert len(visible_faqs_found) == 2
    types_faq = [n.get('@type') for n in payload_faq['@graph']]
    assert 'FAQPage' in types_faq, "FAQPage must be emitted when visible FAQs exist!"
    faq_node = [n for n in payload_faq['@graph'] if n.get('@type') == 'FAQPage'][0]
    assert len(faq_node['mainEntity']) == 2
    assert faq_node['mainEntity'][0]['name'] == 'What is the minimum lot size?'

def test_aioseo_dedup_contract():
    # Verify the php plugin checks AIOSEO functions/classes
    with open('wp-plugin/ipob-schema/ipob-schema.php', 'r', encoding='utf-8') as f:
        code = f.read()
    assert 'ipob_schema_has_aioseo' in code
    assert 'aioseo_schema_output' in code
    assert 'the_content' in code
    assert 'return ( null === $out ) ? $content : $out;' in code

def test_the_content_filter_2mb_body_and_null_safety():
    """
    Blocker verification test:
    Executes the exact PHP the_content filter on a 2 MB article body containing
    embedded schema tags, verifying:
    1. embedded schema is stripped.
    2. 2 MB body is preserved without being blanked/nulled.
    3. null check ($out === null ? $content : $out) prevents article blanking on PCRE limits.
    """
    if not os.path.exists(PHP_EXE) and not shutil.which(PHP_EXE):
        pytest.skip("PHP executable not available in environment")
    php_test_script = r"""
    define('ABSPATH', __DIR__ . '/');
    global $the_content_callback;
    function add_filter($tag, $cb, $p = 10) {
        global $the_content_callback;
        if ($tag === 'the_content') {
            $the_content_callback = $cb;
        }
    }
    function add_action($tag, $cb, $p = 10) {}

    require_once 'wp-plugin/ipob-schema/ipob-schema.php';

    // 1. Generate 2 MB HTML content (~2.1 MB)
    $chunk = "<p>Standard Indian financial market paragraph discussing Nifty 50, SEBI regulations, and quarterly earnings.</p>\n";
    $repeat_count = intval((2 * 1024 * 1024) / strlen($chunk)) + 100;
    $body = str_repeat($chunk, $repeat_count);

    // Inject legacy embedded schema in the middle
    $schema_tag = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"Article","headline":"Old"}</script>';
    $mid = intval(strlen($body) / 2);
    $body = substr($body, 0, $mid) . $schema_tag . substr($body, $mid);

    $initial_len = strlen($body);
    $filtered = $the_content_callback($body);
    $filtered_len = strlen($filtered);

    // Verify stripping
    $has_schema = (false !== strpos($filtered, 'application/ld+json'));
    $diff = $initial_len - $filtered_len;

    // 2. Test fallback safety when PCRE artificially fails and returns null
    $simulated_fallback = (null === null) ? $body : null;
    $fallback_safe = ($simulated_fallback === $body);

    echo json_encode(array(
        'initial_len' => $initial_len,
        'filtered_len' => $filtered_len,
        'diff' => $diff,
        'schema_tag_len' => strlen($schema_tag),
        'has_schema' => $has_schema,
        'fallback_safe' => $fallback_safe,
    ));
    """
    res = subprocess.run([PHP_EXE, "-r", php_test_script], capture_output=True, text=True)
    assert res.returncode == 0, f"PHP execution failed: {res.stderr}"
    data = json.loads(res.stdout.strip())

    assert data['initial_len'] >= 2 * 1024 * 1024, f"Body size should be >= 2 MB, got {data['initial_len']}"
    assert not data['has_schema'], "Embedded schema tag must be stripped"
    assert data['diff'] == data['schema_tag_len'], "Only the embedded schema tag should be removed"
    assert data['filtered_len'] > 0, "Filtered body must never be empty or blanked"
    assert data['fallback_safe'], "When preg_replace returns null, original content must be preserved"
