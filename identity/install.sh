#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PREFIX=${PREFIX:-/usr/local}
PROFILE_DIR="$PREFIX/share/arcanexus/identity"
BIN_DIR="$PREFIX/bin"
mkdir -p "$PROFILE_DIR" "$BIN_DIR"
install -m 0644 "$ROOT/profile.json" "$PROFILE_DIR/profile.json"
install -m 0644 "$ROOT/state_sync.py" "$PROFILE_DIR/state_sync.py"
install -m 0755 "$ROOT/bin/anx-identity" "$BIN_DIR/anx-identity"
printf 'Installed ArcaneXus identity profile: %s/profile.json\n' "$PROFILE_DIR"
printf 'Installed encrypted state sync module: %s/state_sync.py\n' "$PROFILE_DIR"
printf 'Command: %s/anx-identity status\n' "$BIN_DIR"
printf 'Encrypted backup: %s/anx-identity backup\n' "$BIN_DIR"
printf 'Encrypted restore/login: %s/anx-identity login\n' "$BIN_DIR"
printf 'Requires age + rclone; passphrases are entered locally and never stored.\n'
