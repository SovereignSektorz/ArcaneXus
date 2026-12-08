#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
ROOT="$HOME/ArcaneXus"
DEST="$ROOT/morningstar"
cd "$DEST"
sha256sum -c MANIFEST.sha256
python - <<'PY'
import json
from pathlib import Path
s=json.loads(Path("seed.json").read_text())
assert s["name"] == "MorningStar"
assert s["authority"] == "none"
assert s["execution_capability"] is False
assert s["default_profile"] == "OFFLINE"
assert s["invariants"]["ai_consensus_is_authorization"] is False
print("SEED_CONTRACT=PASS")
PY
