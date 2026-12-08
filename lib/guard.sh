#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$HOME/ArcaneXus"

: "${AX_INTENT:?No intent in scope}"
[ -f "$ROOT/ledger/$AX_INTENT.json" ] || {
  echo "Unknown intent: $AX_INTENT" >&2
  exit 9
}

REC="$ROOT/ledger/$AX_INTENT.json"
CEILING="$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["ceiling"])' "$REC")"

case "${1:-}" in
  write)
    TARGET="$(realpath -m "${2:?path required}")"
    case "$TARGET" in
      "$ROOT"/*) ;;
      *)
        [ "${AX_ALLOW_OUTSIDE:-0}" = 1 ] || {
          echo "Path jail: $TARGET" >&2
          exit 9
        }
        ;;
    esac
    ;;
  egress)
    [ "$CEILING" = autonomous ] &&
    [ "${AX_ALLOW_EGRESS:-0}" = 1 ] || {
      echo "Network egress requires explicit authorization" >&2
      exit 9
    }
    ;;
  *)
    echo "Usage: guard.sh write PATH | egress" >&2
    exit 2
    ;;
esac
