#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
command -v python3 >/dev/null 2>&1 || { echo 'Python 3 required: pkg install python'; exit 1; }
python -c 'import cryptography' >/dev/null 2>&1 || { echo 'Missing Ed25519 dependency: pkg install python-cryptography'; exit 1; }
case "$PREFIX" in *com.termux/files/usr*) ;; *) echo 'Run from Termux on Android.'; exit 1;; esac
SRC="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
DEST="$HOME/ArcaneXus"
if [ -e "$DEST" ]; then echo "Refusing to overwrite existing workspace: $DEST"; exit 2; fi
mkdir -p "$HOME/.local/bin"
cp -a "$SRC" "$DEST"
cat > "$HOME/.local/bin/ax" <<'LAUNCHER'
#!/data/data/com.termux/files/usr/bin/bash
exec python3 "$HOME/ArcaneXus/05_Runtime/arcanexus.py" "$@"
LAUNCHER
chmod 700 "$HOME/.local/bin/ax"
echo 'Installed. Ensure ~/.local/bin is on PATH, then run: ax status'
