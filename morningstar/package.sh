#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
OUT="$ROOT/dist"
mkdir -p "$OUT"
NAME="MorningStar-XCover-Termux-1.0.0"
TMP="$OUT/$NAME"
rm -rf "$TMP"
mkdir -p "$TMP"
cp "$ROOT/morningstar.py" "$ROOT/init.sh" "$ROOT/install.sh" "$ROOT/README.md" "$TMP/"
chmod 700 "$TMP/install.sh"
(cd "$TMP" && sha256sum morningstar.py init.sh install.sh README.md > MANIFEST.sha256)
(cd "$OUT" && zip -qr "$NAME.zip" "$NAME")
sha256sum "$OUT/$NAME.zip" > "$OUT/$NAME.zip.sha256"
echo "$OUT/$NAME.zip"
