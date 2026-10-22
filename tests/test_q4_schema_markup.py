import os
import zipfile
import json
import pytest
from tools.validate_schema_10_samples import build_schema_for_post, validate_schema, extract_visible_faqs

PHP_EXE = r"C:\Users\Raj K Verma\AppData\Local\Microsoft\WinGet\Packages\PHP.PHP.8.3_Microsoft.Winget.Source_8wekyb3d8bbwe\php.exe"

def test_php_syntax():
    import subprocess
    plugin_php = 'wp-plugin/ipob-schema/ipob-schema.php'
    assert os.path.exists(plugin_php), "ipob-schema.php must exist"
    res = subprocess.run([PHP_EXE, '-l', plugin_php], capture_output=True, text=True)
    assert res.returncode == 0, f"PHP syntax error: {res.stderr}"
    assert "No syntax errors detected" in res.stdout

def test_zip_packaging():
    zip_path = 'wp-plugin/dist/ipob-schema-1.0.0.zip'
    assert os.path.exists(zip_path), "Plugin zip must exist"
    with zipfile.ZipFile(zip_path, 'r') as z:
        names = z.namelist()
        assert 'ipob-schema/ipob-schema.php' in names

def test_10_samples_schema_validation():
    posts = json.load(open('data/all_wp_posts_cache.json', encoding='utf-8'))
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
