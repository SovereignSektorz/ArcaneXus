"""Age-encrypted, user-invoked MorningStar state snapshots over rclone.

No keys or passphrases are stored. Restore is additive and requires an
interactive confirmation. No remote deletes or automatic background sync.
"""
from __future__ import annotations
import datetime as dt
import fnmatch
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

REMOTE_DEFAULT = "gdrive:ArcaneXus_Sovereign_Sync/identity"
SKIP_DIRS = {".git", "__pycache__", ".cache", "node_modules"}
SKIP_PATTERNS = (
    "*.pyc", "*.pyo", "*.key", "*.pem", "*.p12", "*.pfx",
    "*.db-wal", "*.db-shm", "*.sqlite-wal", "*.sqlite-shm",
    "*.sock", "*.token", "rclone.conf", ".env", ".env.*",
)

def _run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def _require_interactive():
    if not sys.stdin.isatty():
        print("INTERACTIVE_TERMINAL_REQUIRED: run this command directly in the ArcaneXus terminal.")
        return False
    return True

def _home():
    return pathlib.Path(os.environ.get("ANX_HOME", pathlib.Path.home() / "ArcaneXus")).expanduser()

def _remote():
    return os.environ.get("ANX_IDENTITY_REMOTE", REMOTE_DEFAULT).rstrip("/")

def _data_home():
    return pathlib.Path(os.environ.get("ANX_DATA_HOME", _home().parent)).expanduser()

def _safe_copy_tree(source: pathlib.Path, target: pathlib.Path):
    if not source.is_dir():
        return 0
    count = 0
    target.mkdir(parents=True, exist_ok=True)
    for current, dirs, files in os.walk(source, followlinks=False):
        base = pathlib.Path(current)
        rel = base.relative_to(source)
        outdir = target / rel
        outdir.mkdir(parents=True, exist_ok=True)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (base / d).is_symlink()]
        for name in files:
            src = base / name
            if src.is_symlink() or not src.is_file():
                continue
            if any(fnmatch.fnmatch(name, pat) for pat in SKIP_PATTERNS):
                continue
            shutil.copy2(src, outdir / name)
            count += 1
    return count

def _sqlite_backup(source: pathlib.Path, target: pathlib.Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(str(source))
    dst = sqlite3.connect(str(target))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()

def _make_snapshot(stage: pathlib.Path, profile: pathlib.Path):
    home = _data_home()
    root = _home()
    state = stage / "ArcaneXus"
    state.mkdir(parents=True, exist_ok=True)
    (state / "identity").mkdir(parents=True, exist_ok=True)
    shutil.copy2(profile, state / "identity" / "profile.json")
    sources = ["identity/profile.json"]
    count = 1

    ms = home / "MorningStar_Drive"
    if ms.is_dir():
        count += _safe_copy_tree(ms, state / "MorningStar_Drive")
        sources.append("MorningStar_Drive")

    chat = root / "06_Ledger" / "chat_history.db"
    if chat.is_file():
        _sqlite_backup(chat, state / "06_Ledger" / "chat_history.db")
        count += 1
        sources.append("06_Ledger/chat_history.db")

    for rel in (".local/share/anx_vault", ".arcanexus/vault"):
        src = home / rel
        if src.is_dir():
            copied = _safe_copy_tree(src, state / rel)
            if copied:
                count += copied
                sources.append(rel)

    ident = json.loads((state / "identity" / "profile.json").read_text(encoding="utf-8"))
    manifest = {
        "schema": "anx.morningstar.state.v1",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "canonical_id": ident["identity"]["canonical_id"],
        "sources": sources,
        "file_count": count + 1,
        "restore_mode": "additive; no remote or local deletion",
    }
    (state / "MORNINGSTAR_STATE_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return state, manifest

def backup(profile: pathlib.Path):
    if not _require_interactive():
        return 5
    if not shutil.which("age") or not shutil.which("rclone"):
        print("MISSING_DEPENDENCY: install age and rclone.")
        return 6
    root = _home()
    if not root.is_dir():
        print(f"ARCANEXUS_HOME_NOT_FOUND: {root}")
        return 7
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    with tempfile.TemporaryDirectory(prefix="anx-identity-") as td:
        tmp = pathlib.Path(td)
        state, manifest = _make_snapshot(tmp / "stage", profile)
        archive = tmp / "morningstar-state.tar.gz"
        encrypted = tmp / "morningstar-state.tar.gz.age"
        with tarfile.open(archive, "w:gz") as tf:
            tf.add(state, arcname="ArcaneXus", recursive=True)
        os.chmod(archive, 0o600)
        print("Encrypting MorningStar state with an age passphrase. The passphrase is not stored.")
        _run(["age", "-p", "-o", str(encrypted), str(archive)])
        os.chmod(encrypted, 0o600)
        remote_path = f"{_remote()}/morningstar-state-{stamp}.tar.gz.age"
        _run(["rclone", "copyto", str(encrypted), remote_path])
    print(f"BACKUP_UPLOADED: {remote_path}")
    print(f"FILES_SNAPSHOTTED: {manifest['file_count']}")
    print("Encryption: age passphrase; no plaintext archive or key retained.")
    return 0

def _valid_members(tf: tarfile.TarFile):
    for member in tf.getmembers():
        p = pathlib.PurePosixPath(member.name)
        if p.is_absolute() or ".." in p.parts:
            raise ValueError("unsafe archive path")
        if not (member.isdir() or member.isfile()):
            raise ValueError("archive contains unsupported link or special file")

def _backup_existing(source: pathlib.Path, target: pathlib.Path):
    if not source.exists():
        return
    if source.is_symlink():
        return
    if source.is_dir():
        _safe_copy_tree(source, target)
    elif source.name == "chat_history.db":
        _sqlite_backup(source, target)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)

def _restore_tree(source: pathlib.Path, target: pathlib.Path):
    if source.is_dir():
        _safe_copy_tree(source, target)

def login(profile: pathlib.Path):
    if not _require_interactive():
        return 5
    if not shutil.which("age") or not shutil.which("rclone"):
        print("MISSING_DEPENDENCY: install age and rclone.")
        return 6
    listing = subprocess.run(
        ["rclone", "lsf", _remote(), "--files-only"],
        capture_output=True, text=True
    )
    if listing.returncode:
        print("REMOTE_STATE_LIST_FAILED: check the rclone remote and network.")
        return 8
    names = sorted(
        n.strip() for n in listing.stdout.splitlines()
        if n.strip().startswith("morningstar-state-") and n.strip().endswith(".tar.gz.age")
    )
    if not names:
        print("NO_ENCRYPTED_STATE_BACKUP: run anx-identity backup on the source device first.")
        return 9
    remote_path = f"{_remote()}/{names[-1]}"
    with tempfile.TemporaryDirectory(prefix="anx-login-") as td:
        tmp = pathlib.Path(td)
        encrypted = tmp / "state.tar.gz.age"
        archive = tmp / "state.tar.gz"
        _run(["rclone", "copyto", remote_path, str(encrypted)])
        print("Decrypting the latest MorningStar snapshot. Enter the same age passphrase used at backup.")
        _run(["age", "-d", "-o", str(archive), str(encrypted)])
        extracted = tmp / "restore"
        extracted.mkdir()
        with tarfile.open(archive, "r:gz") as tf:
            _valid_members(tf)
            tf.extractall(extracted, filter="data")
        state = extracted / "ArcaneXus"
        manifest_path = state / "MORNINGSTAR_STATE_MANIFEST.json"
        archived_profile = state / "identity" / "profile.json"
        if not manifest_path.is_file() or not archived_profile.is_file():
            print("INVALID_STATE_ARCHIVE: manifest or identity profile missing.")
            return 10
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        archived = json.loads(archived_profile.read_text(encoding="utf-8"))
        current = json.loads(profile.read_text(encoding="utf-8"))
        if manifest.get("schema") != "anx.morningstar.state.v1":
            print("INVALID_STATE_ARCHIVE: unsupported schema.")
            return 10
        if archived["identity"]["canonical_id"] != current["identity"]["canonical_id"]:
            print("IDENTITY_MISMATCH: archive belongs to a different ArcaneXus identity.")
            return 11
        print(f"Verified identity: {archived['identity']['display']}")
        print(f"Snapshot date: {manifest.get('created_utc')}")
        print("Contents: " + ", ".join(manifest.get("sources", [])))
        answer = input("Type RESTORE to merge this encrypted state into this system: ").strip()
        if answer != "RESTORE":
            print("RESTORE_CANCELLED: no files changed.")
            return 12

        root = _home()
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_root = root / "09_Recovery_Snapshots" / f"morningstar_pre_login_{stamp}"
        targets = [
            (state / "MorningStar_Drive", _data_home() / "MorningStar_Drive", "MorningStar_Drive"),
            (state / "06_Ledger" / "chat_history.db", root / "06_Ledger" / "chat_history.db", "06_Ledger/chat_history.db"),
            (state / ".local" / "share" / "anx_vault", _data_home() / ".local/share/anx_vault", ".local/share/anx_vault"),
            (state / ".arcanexus" / "vault", _data_home() / ".arcanexus/vault", ".arcanexus/vault"),
        ]
        for src, dst, rel in targets:
            if src.exists() and dst.exists():
                _backup_existing(dst, backup_root / rel)
        for src, dst, rel in targets:
            if not src.exists():
                continue
            if rel.endswith("chat_history.db"):
                _sqlite_backup(src, dst)
            else:
                _restore_tree(src, dst)
        if backup_root.exists():
            print(f"PRE_RESTORE_BACKUP: {backup_root}")
    print("LOGIN_RESTORE_COMPLETE: MorningStar state merged. No remote files deleted.")
    return 0
