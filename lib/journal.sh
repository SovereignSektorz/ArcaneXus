#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="$HOME/ArcaneXus"
mkdir -p "$ROOT/journal"
MONTH="$(date +%Y-%m)"
FILE="$ROOT/journal/$MONTH.jsonl"
LOCK="$ROOT/state/journal.lock"
mkdir -p "$ROOT/state"

# Serialize appends so concurrent writers cannot fork the chain.
exec 9>"$LOCK"
flock -x 9

PREV="GENESIS"
if [ -s "$FILE" ]; then
  PREV="$(tail -n 1 "$FILE" | sha256sum | awk '{print $1}')"
fi

IID="${1:?intent id required}"
EVENT="${2:?event required}"
PAYLOAD="${3:-}"

python - "$FILE" "$IID" "$EVENT" "$PAYLOAD" "$PREV" <<'PY'
import datetime, hashlib, json, os, sys
path, iid, event, payload, prev = sys.argv[1:]
record = {
    "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "intent": iid,
    "event": event,
    "payload_sha256": hashlib.sha256(payload.encode()).hexdigest(),
    "prev": prev,
}
line = json.dumps(record, sort_keys=True, separators=(",", ":"))
with open(path, "a", encoding="utf-8") as f:
    f.write(line + "\n")
    f.flush()
    os.fsync(f.fileno())
print(hashlib.sha256(line.encode()).hexdigest())
PY
