#!/usr/bin/env bash
# Packs wp-plugin/<name> into wp-plugin/dist/<name>-<version>.zip (version from the plugin header).
# Usage: tools/build_plugin_zip.sh [name ...]   (default: every plugin folder under wp-plugin/)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$REPO/wp-plugin/dist"
NAMES=("$@")
if [ ${#NAMES[@]} -eq 0 ]; then
  for d in "$REPO"/wp-plugin/*/; do n=$(basename "$d"); [ -f "$d/$n.php" ] && NAMES+=("$n"); done
fi
for NAME in "${NAMES[@]}"; do
  VER=$(sed -n 's/^ \* Version: *//p' "$REPO/wp-plugin/$NAME/$NAME.php" | head -1 | tr -d '[:space:]')
  OUT="$REPO/wp-plugin/dist/$NAME-$VER.zip"
  rm -f "$OUT"
  (cd "$REPO/wp-plugin" && zip -qr -X "$OUT" "$NAME" -x '*.DS_Store')
  echo "$OUT"
done
