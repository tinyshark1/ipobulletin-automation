#!/usr/bin/env bash
# One-shot local/CI run: mock API + WordPress (php -S) + checks. Needs DB_* env and composer deps in tests/wp/vendor.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../.." && pwd)"
export WP_DIR="${WP_DIR:-$HERE/.wp}" WP_CORE="${WP_CORE:-$HERE/vendor/johnpbloch/wordpress-core}"
export WP_CLI="${WP_CLI:-$HERE/vendor/wp-cli/wp-cli/php/boot-fs.php}"
export SITE_URL="${SITE_URL:-http://127.0.0.1:8080}" API_URL="${API_URL:-http://127.0.0.1:8090}"
php -S 127.0.0.1:8090 "$HERE/mock_api.php" >/tmp/ipob-mock-api.log 2>&1 &
MOCK=$!
bash "$HERE/setup_wp.sh"
php -S 127.0.0.1:8080 -t "$WP_DIR" "$HERE/router.php" >/tmp/ipob-wp.log 2>&1 &
WEB=$!
trap 'kill $MOCK $WEB 2>/dev/null || true' EXIT
for i in $(seq 1 20); do curl -fs "$SITE_URL/" >/dev/null && break; sleep 1; done
rc=0
python3 "$HERE/check_hubs.py" || rc=1
WP_APP_PASSWORD="$(cat "$WP_DIR/.app-password")" READER_APP_PASSWORD="$(cat "$WP_DIR/.app-password-reader")" \
  python3 "$HERE/check_mail.py" || rc=1
WP_APP_PASSWORD="$(cat "$WP_DIR/.app-password")" READER_APP_PASSWORD="$(cat "$WP_DIR/.app-password-reader")" \
  python3 "$HERE/check_publisher.py" || rc=1
# Browser checks for the ticker popover (needs Playwright + Chromium; skipped when unavailable locally, required in CI)
export NODE_PATH="${NODE_PATH:-$HERE/node_modules:$(npm root -g 2>/dev/null)}"
if node -e "require('playwright')" 2>/dev/null; then
  node "$HERE/check_ticker.js" || rc=1
elif [ -n "${CI:-}" ]; then
  echo "FAIL playwright not installed in CI"; rc=1
else
  echo "SKIP ticker browser checks (playwright not installed)"
fi
exit $rc
