"""Static checks on wp-plugin/ipob-publisher: no key in URLs, POST-only trigger, admin-only status/watchdog, no force."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
PHP = (ROOT / "wp-plugin" / "ipob-publisher" / "ipob-publisher.php").read_text(encoding="utf-8")


def route(name):
    start = PHP.index("register_rest_route( 'ipob-publisher/v1', '/" + name + "'")
    nxt = PHP.find("register_rest_route(", start + 1)
    return PHP[start:nxt if nxt > 0 else None]


def test_key_never_read_from_url_or_body():
    assert "get_param( 'key' )" not in PHP and "get_param('key')" not in PHP
    assert "$_GET['key']" not in PHP and "$_REQUEST['key']" not in PHP
    assert "?key=" not in re.sub(r"(//|\*).*", "", PHP)        # only mentioned in comments
    assert "get_header( 'Authorization' )" in PHP


def test_trigger_is_post_only():
    t = route("trigger")
    assert re.search(r"'methods'\s*=>\s*'POST'", t)
    assert "'GET'" not in t


def test_status_and_watchdog_need_admin():
    for name in ("status", "watchdog"):
        assert "'permission_callback' => 'ipob_publisher_admin_only'" in route(name), name
    assert "current_user_can( 'manage_options' )" in PHP


def test_dispatch_never_forces():
    assert "$force = false;" in PHP
    pub = (ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8")
    m = re.search(r"force:\s*\n(?:\s+\w+:.*\n)*?\s+default: '(\w+)'", pub)
    assert m and m.group(1) == "false"


def test_token_documented():
    doc = (ROOT / "wp-plugin" / "ipob-publisher" / "README.md").read_text(encoding="utf-8")
    for s in ("Fine-grained", "Only select repositories", "Actions: Read and write", "90 days or less"):
        assert s in doc
