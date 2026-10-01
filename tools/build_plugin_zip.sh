#!/usr/bin/env bash
# Packs wp-plugin/ipob-hubs into wp-plugin/dist/ipob-hubs-<version>.zip (version from the plugin header).
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
VER=$(sed -n 's/^ \* Version: *//p' "$REPO/wp-plugin/ipob-hubs/ipob-hubs.php" | head -1 | tr -d '[:space:]')
mkdir -p "$REPO/wp-plugin/dist"
OUT="$REPO/wp-plugin/dist/ipob-hubs-$VER.zip"
rm -f "$OUT"
(cd "$REPO/wp-plugin" && zip -qr -X "$OUT" ipob-hubs -x '*.DS_Store')
echo "$OUT"
