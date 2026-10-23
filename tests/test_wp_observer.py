"""ipob-publisher 1.4.0 (layer L2): bank sync, observer decisions (PHP CLI), plugin wiring. The end-to-end flow on a
real WordPress (lock, outcomes, generator, dispatch, alert) is tests/wp/check_publisher.py in wp-plugin.yml."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "wp-plugin" / "ipob-publisher"
PHP = (PLUGIN / "ipob-publisher.php").read_text(encoding="utf-8")
G = (PLUGIN / "includes" / "guarantee.php").read_text(encoding="utf-8")


def test_bank_json_matches_the_python_bank():
    from tools.export_evergreen_bank import bank_json
    assert (PLUGIN / "data" / "evergreen-bank.json").read_text() == bank_json(), \
        "run: python tools/export_evergreen_bank.py"


def _php(code):
    stub = ("<?php define('ABSPATH', '/'); function add_filter(){} function add_action(){} "
            f"require '{PLUGIN / 'includes' / 'guarantee.php'}'; ")
    return subprocess.run(["php", "-r", stub[5:] + code], capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(not shutil.which("php"), reason="php CLI not installed")
def test_observer_decisions():
    cases = {
        "ipob_publisher_observer_decide(20, false, '', array())": "none",                         # before :25
        "ipob_publisher_observer_decide(30, true, '', array())": "none",                          # slot has a post
        "ipob_publisher_observer_decide(26, false, 'no_candidate', array())": "dispatch_recovery",
        "ipob_publisher_observer_decide(26, false, 'api_error', array())": "dispatch_backup",
        "ipob_publisher_observer_decide(26, false, '', array())": "dispatch_recovery",            # L1 never ran
        "ipob_publisher_observer_decide(33, false, 'held', array('dispatched'=>true))": "none",   # wait for L1
        "ipob_publisher_observer_decide(41, false, 'held', array('dispatched'=>true))": "self_publish",
        "ipob_publisher_observer_decide(27, false, '', array('dispatch_failed'=>true))": "self_publish",
        "ipob_publisher_observer_decide(50, false, '', array('dispatched'=>true,'self_tried'=>true))": "none",
    }
    code = "".join(f"echo {c}, \"\\n\";" for c in cases)
    assert _php(code).split() == list(cases.values())


@pytest.mark.skipif(not shutil.which("php"), reason="php CLI not installed")
def test_article_check_rejects_dates_and_thin_text():
    ok = "<p>" + "word " * 450 + "</p>"
    out = _php(f"echo json_encode(array(ipob_publisher_check_article('{ok}'), "
               f"ipob_publisher_check_article('<p>short</p>'), "
               f"ipob_publisher_check_article('{ok}<p>The issue opens on 12 October.</p>')));"
               "function wp_strip_all_tags($s){return strip_tags($s);}")
    good, thin, dated = json.loads(out)
    assert good == "" and "words" in thin and "calendar date" in dated


def test_plugin_is_1_4_2_and_wired():
    assert re.search(r"\* Version:\s+1\.4\.2", PHP) and "define( 'IPOB_PUBLISHER_VERSION', '1.4.2' );" in PHP
    assert "require_once IPOB_PUBLISHER_DIR . 'includes/guarantee.php';" in PHP
    assert "ipob_publisher_render_layers_table();" in PHP
    for route in ("/slot-lock", "/outcome", "/observer", "/generate-evergreen"):
        block = G[G.index(f"'{route}'"):][:900]
        assert "'permission_callback' => 'ipob_publisher_admin_only'" in block, route


def test_dispatch_inputs_and_never_force():
    assert "$force = false;" in PHP
    assert "array( 'recovery', 'model', 'source' )" in PHP and "sanitize_key( $extra_inputs[ $k ] )" in PHP
    assert "422 === (int) wp_remote_retrieve_response_code( $response )" in PHP
    pub = (ROOT / ".github" / "workflows" / "publish.yml").read_text()
    for name in ("recovery:", "model:", "source:"):
        assert name in pub


def test_gemini_key_is_write_only_and_never_in_a_url():
    assert "'x-goog-api-key' => $key" in G and "?key=" not in G
    assert 'type="password" id="ipob_publisher_gemini_key" value=""' in PHP


def test_evergreen_post_is_safe():
    assert "'post_category' => $cat ? array( $cat ) : array()" in G and "'IPO Guides'" in G
    assert "ipob_publisher_get_today_count() >= $cap" in G
    assert "ipob_publisher_slot_lock( $slot, 'L2', 900 )" in G and "get_page_by_path( $target_slug" in G
    assert "'gemini-3.8-flash', 'gemini-3.5-flash'" in G
    assert "outside 07:00-20:30 IST" in G
    assert "maximum 2 fallback evergreen posts reached" in G
    assert "Never fall back to recycling recent post thumbnails" in G
