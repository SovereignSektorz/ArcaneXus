#!/data/data/com.termux/files/usr/bin/bash
# Non-destructive ArcaneXus Drive mirror. No delete operations.
set -Eeuo pipefail; umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; REMOTE='gdrive:ArcaneXus'; MIRROR='gdrive:ArcaneXus_Sovereign_Sync'
STATE="$ROOT/sync_hub/drive_sync"; STAMP="$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$STATE" "$ROOT/logs"
LOG="$ROOT/logs/drive_sync_$STAMP.log"; exec > >(tee -a "$LOG") 2>&1
EXCLUDES=(--exclude '*.key' --exclude '*.pem' --exclude '*.p12' --exclude '*.pfx' --exclude 'wg-matrix0.conf' --exclude 'spendable_keys_export.json' --exclude '*.db-wal' --exclude '*.db-shm' --exclude '*.sock' --exclude '.git/**' --exclude '__pycache__/**' --exclude '*.pyc')
need_remote(){ command -v rclone >/dev/null; rclone listremotes | grep -qx 'gdrive:'; }
audit(){
 need_remote
 for d in architecture source sync_hub release models ledger wiki_offline_library; do rclone lsf "$REMOTE/$d" --max-depth 1 >/dev/null 2>&1 && echo "PRESENT $REMOTE/$d" || echo "MISSING_OR_UNREADABLE $REMOTE/$d"; done
 for d in 20261026_XCover_Unified 20261102_Kayla_macOS 20261118_SANDISK_FULL Runtime_Mirror; do rclone lsf "$MIRROR/$d" --max-depth 1 >/dev/null 2>&1 && echo "PRESENT $MIRROR/$d" || echo "MISSING_OR_UNREADABLE $MIRROR/$d"; done
 rclone lsf "$REMOTE" --recursive --files-only --max-depth 2 > "$STATE/REMOTE_MASTER_INDEX_$STAMP.tsv"
 rclone lsf "$MIRROR" --recursive --files-only --max-depth 2 > "$STATE/REMOTE_MIRROR_INDEX_$STAMP.tsv"
 find "$ROOT" -type f ! -path '*/.git/*' ! -path '*/__pycache__/*' -print0 | sort -z | xargs -0 -r sha256sum > "$STATE/LOCAL_SHA256_$STAMP.txt"
 python3 - "$STATE" "$STAMP" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]); s=sys.argv[2]
items=[]
for label in ('REMOTE_MASTER_INDEX','REMOTE_MIRROR_INDEX'):
 f=p/f'{label}_{s}.tsv'
 items += [{'source':label,'path':x} for x in f.read_text().splitlines() if x]
idx={'schema':'anx.drive.master-index.v1','stamp_utc':s,'remote_root':'gdrive:ArcaneXus','mirror_root':'gdrive:ArcaneXus_Sovereign_Sync','remote_file_count':sum(x['source']=='REMOTE_MASTER_INDEX' for x in items),'mirror_file_count':sum(x['source']=='REMOTE_MIRROR_INDEX' for x in items),'files':items}
out=p/f'MASTER_INDEX_{s}.json'; out.write_text(json.dumps(idx,indent=2)+'\n')
print(f'MASTER_INDEX={out} remote_files={idx["remote_file_count"]} mirror_files={idx["mirror_file_count"]}')
PY
 echo "LOCAL_FILES=$(wc -l < "$STATE/LOCAL_SHA256_$STAMP.txt")"; echo "LOG=$LOG"
}
plan(){ need_remote; rclone copy "$REMOTE" "$ROOT" --dry-run --update --checksum --create-empty-src-dirs "${EXCLUDES[@]}" --stats 5s --stats-one-line; rclone copy "$ROOT" "$REMOTE" --dry-run --ignore-existing "${EXCLUDES[@]}" --stats 5s --stats-one-line; echo 'PLAN_ONLY: no files changed'; }
pull(){ [[ "${1:-}" == '--apply-pull' ]] || { echo 'Require --apply-pull'; exit 20; }; need_remote; local b="$ROOT/09_Recovery_Snapshots/drive_pre_pull_$STAMP"; mkdir -p "$b"; rclone copy "$REMOTE" "$ROOT" --update --checksum --backup-dir "$b" --create-empty-src-dirs "${EXCLUDES[@]}"; echo "PULL_COMPLETE backup=$b"; }
push(){ [[ "${1:-}" == '--apply-push' ]] || { echo 'Require --apply-push'; exit 21; }; need_remote; rclone copy "$ROOT" "$REMOTE" --ignore-existing "${EXCLUDES[@]}"; echo 'PUSH_COMPLETE: existing remote paths were not overwritten.'; }
case "${1:-}" in audit) audit;; plan) plan;; pull) shift; pull "${1:-}";; push) shift; push "${1:-}";; *) echo 'Usage: ax_drive_sync.sh {audit|plan|pull --apply-pull|push --apply-push}'; exit 2;; esac
