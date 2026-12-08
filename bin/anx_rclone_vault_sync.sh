#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

LOCAL_BASE="$HOME/ArcaneXus"
REMOTE_TARGET="gdrive:ArcaneXus_Sovereign_Sync"
SNAP_PATH="${REMOTE_TARGET}/snapshots"
LOG_DIR="${LOCAL_BASE}/logs"
TIMESTAMP=$(date -u +"%Y%m%dT%H%M%SZ")
ARCHIVE_NAME="ArcaneXus_${TIMESTAMP}.tar"
LOG_FILE="${LOG_DIR}/rclone_sync_${TIMESTAMP}.log"
mkdir -p "${LOCAL_BASE}" "${LOG_DIR}"

EXCLUDE_FILE="$(mktemp)"
trap 'rm -f "${EXCLUDE_FILE}"' EXIT
cat << 'EXCL' > "${EXCLUDE_FILE}"
*.key
*.pem
wg-matrix0.conf
spendable_keys_export.json
*.db-wal
*.db-shm
*.sock
*.ipc
/dev/shm/**
.git/**
__pycache__/**
*.pyc
tmp/**
EXCL

if ! command -v rclone >/dev/null 2>&1; then
    echo "[ANX-SYNC-ERROR] rclone missing." | tee -a "${LOG_FILE}"
    exit 1
fi

tar -cf - -C "${LOCAL_BASE}" --exclude-from="${EXCLUDE_FILE}" . \
  | pv -pterb \
  | rclone rcat "${SNAP_PATH}/${ARCHIVE_NAME}" \
      --tpslimit 2 \
      --tpslimit-burst 2 \
      --retries 5 \
      --retries-sleep 15s \
      --low-level-retries 10 \
      --log-file="${LOG_FILE}" \
      --log-level INFO

echo "[VERIFIED] Streamed ${ARCHIVE_NAME} -> ${SNAP_PATH}/" | tee -a "${LOG_FILE}"
rclone lsl "${SNAP_PATH}" --tpslimit 2 --tpslimit-burst 2 2>&1 | pv -pterb
