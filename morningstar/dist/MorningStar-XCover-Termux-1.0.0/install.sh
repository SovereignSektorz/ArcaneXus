#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
case "${PREFIX:-}" in *com.termux/files/usr*) ;; *) echo "Run this installer inside Termux."; exit 1;; esac
SRC="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
DEST="$HOME/.local/share/morningstar"
BIN="$HOME/.local/bin"
mkdir -p "$DEST" "$BIN"
[ -f "$DEST/morningstar.py" ] && cp "$DEST/morningstar.py" "$DEST/morningstar.py.bak.$(date +%Y%m%d%H%M%S)"
install -m 700 "$SRC/morningstar.py" "$DEST/morningstar.py"
cat > "$BIN/morningstar" <<'LAUNCH'
#!/data/data/com.termux/files/usr/bin/bash
exec python3 "$HOME/.local/share/morningstar/morningstar.py" "$@"
LAUNCH
chmod 700 "$BIN/morningstar"
if [ -f "$HOME/.bashrc" ]; then cp "$HOME/.bashrc" "$HOME/.bashrc.pre_morningstar_install.$(date +%Y%m%d%H%M%S).bak"; fi
touch "$HOME/.bashrc"
if ! grep -q 'MORNINGSTAR_SHELL_BEGIN' "$HOME/.bashrc"; then
cat >> "$HOME/.bashrc" <<'RC'

# MORNINGSTAR_SHELL_BEGIN
[ -f "$HOME/.local/share/morningstar/init.sh" ] && source "$HOME/.local/share/morningstar/init.sh"
# MORNINGSTAR_SHELL_END
RC
fi
install -m 600 "$SRC/init.sh" "$DEST/init.sh"
echo "MorningStar installed. Open a new Termux session or run: source ~/.bashrc"
