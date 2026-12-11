#!/usr/bin/env python3
import os, re, json, csv, sys, stat, time, hashlib, sqlite3
import zipfile, subprocess
from pathlib import Path
from datetime import datetime

HOME = Path.home()
OUT = HOME / "ArcaneXus" / "audits"
OUT.mkdir(parents=True, exist_ok=True)
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
REPORT = OUT / f"mount_audit_{STAMP}.jsonl"
SUMMARY = OUT / f"mount_audit_{STAMP}_summary.json"
CSVFILE = OUT / f"mount_audit_{STAMP}.csv"

TERMS = re.compile(
    r"receipt|pending[_ -]?id|transaction|txid|tx[_ -]?hash|"
    r"block[_ -]?(height|hash|number)|blockchain|explorer|"
    r"bounty|payout|payment|paid|unpaid|reward|claim|"
    r"ledger|wallet|balance|transfer|settlement|"
    r"RTC[a-fA-F0-9]{20,}|0x[a-fA-F0-9]{40}|"
    r"\b[a-fA-F0-9]{64}\b|ML-\d{4}-\d{2}-\d{2}-\d+",
    re.I
)
HASH64 = re.compile(r"(?i)\b(?:0x)?[a-f0-9]{64}\b")
RTC = re.compile(r"(?i)\bRTC[a-f0-9]{30,}\b")
EVM = re.compile(r"(?i)\b0x[a-f0-9]{40}\b")
REDACT = re.compile(
    r"(?i)(private[_ -]?key|seed|mnemonic|password|secret|api[_ -]?key)"
    r'(["\s:=]+)([^,\s"\]}]{6,})'
)
TEXT_EXT = {
    ".txt",".log",".md",".json",".jsonl",".csv",".tsv",".xml",".html",
    ".htm",".yaml",".yml",".toml",".ini",".conf",".py",".sh",".sql",
    ".rst",".out",".dat",".ts",".js",".rs",".go",".env.example"
}
SKIP_DIRS = {
    "node_modules",".npm",".cache",".gradle","models","model",
    "proc","sys","dev","lost+found"
}
SKIP_NAMES = {
    "keystore","keystore.json","wallet.dat","id_rsa","id_ed25519",
    ".env",".env.local","secrets.json","credentials.json"
}
PSEUDO_FS = {
    "proc","sysfs","devtmpfs","devpts","cgroup","cgroup2","overlay",
    "tmpfs","tracefs","debugfs","securityfs","pstore","configfs",
    "selinuxfs","binder","rpc_pipefs","fusectl"
}

counts = {
    "mounts_seen": 0, "roots_scanned": 0, "files_seen": 0,
    "files_read": 0, "matches": 0, "sqlite_dbs": 0,
    "zip_docs": 0, "git_repos": 0, "access_errors": 0,
    "oversize_skipped": 0, "sensitive_skipped": 0
}
seen_files = set()
seen_roots = set()
rows = []

def emit(kind, **data):
    row = {"time": datetime.now().astimezone().isoformat(),
           "kind": kind, **data}
    rows.append(row)
    with REPORT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

def decode_mount(s):
    return re.sub(r"\\([0-7]{3})",
                  lambda m: chr(int(m.group(1), 8)), s)

def get_mounts():
    result = []
    try:
        with open("/proc/self/mountinfo", encoding="utf-8") as f:
            for line in f:
                p = line.split()
                if "-" not in p:
                    continue
                i = p.index("-")
                mount = decode_mount(p[4])
                fs = p[i+1]
                source = decode_mount(p[i+2]) if len(p) > i+2 else ""
                result.append({
                    "mount": mount, "filesystem": fs,
                    "source": source, "options": p[5]
                })
    except Exception as e:
        emit("ERROR", stage="mount_inventory", error=str(e))
    return result

def is_data_mount(m):
    p = m["mount"]
    fs = m["filesystem"]
    if fs in PSEUDO_FS:
        return False
    if p == "/":
        return False
    prefixes = (
        "/storage", "/sdcard", "/mnt", "/media", "/run/media",
        "/data/data/com.termux", "/data/user/0/com.termux",
        str(HOME)
    )
    return p.startswith(prefixes)

def safe_snippet(s):
    s = REDACT.sub(r"\1\2[REDACTED]", s)
    s = re.sub(r"(?i)(authorization:\s*bearer\s+)\S+", r"\1[REDACTED]", s)
    return s[:900]

def record_match(path, source, line_no, content):
    counts["matches"] += 1
    emit("MATCH", path=str(path), source=source,
         line=line_no, evidence=safe_snippet(content))

def scan_text(path):
    try:
        if path.stat().st_size > 30 * 1024 * 1024:
            counts["oversize_skipped"] += 1
            return
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for n, line in enumerate(f, 1):
                if TERMS.search(line):
                    record_match(path, "text", n, line.strip())
        counts["files_read"] += 1
    except PermissionError:
        counts["access_errors"] += 1
    except Exception as e:
        emit("READ_ERROR", path=str(path), error=str(e))

def scan_sqlite(path):
    try:
        uri = "file:" + str(path) + "?mode=ro"
        db = sqlite3.connect(uri, uri=True, timeout=2)
        counts["sqlite_dbs"] += 1
        cur = db.cursor()
        tables = cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        for (table,) in tables:
            safe_table = table.replace('"', '""')
            try:
                cols = cur.execute(
                    f'PRAGMA table_info("{safe_table}")'
                ).fetchall()
                names = [c[1] for c in cols]
                if not names:
                    continue
                # Only inspect likely evidence columns.
                selected = [n for n in names if TERMS.search(n)]
                if not selected:
                    selected = names[:30]
                qcols = ",".join('"' + n.replace('"','""') + '"'
                                 for n in selected)
                query = f'SELECT {qcols} FROM "{safe_table}" LIMIT 5000'
                for ix, row in enumerate(cur.execute(query), 1):
                    val = " | ".join(str(x) for x in row if x is not None)
                    if TERMS.search(val):
                        record_match(path, f"sqlite:{table}", ix, val)
            except Exception as e:
                emit("SQLITE_TABLE_ERROR", path=str(path),
                     table=table, error=str(e))
        db.close()
    except Exception as e:
        emit("SQLITE_ERROR", path=str(path), error=str(e))

def scan_zip_document(path):
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            candidates = [
                n for n in names
                if n.endswith((".xml",".rels"))
                and ("sharedStrings" in n or "sheet" in n
                     or "document" in n or "comments" in n)
            ]
            for name in candidates:
                try:
                    raw = z.read(name).decode("utf-8", "replace")
                    for n, line in enumerate(raw.splitlines(), 1):
                        if TERMS.search(line):
                            record_match(path, "archive:" + name, n, line)
                except Exception:
                    pass
        counts["zip_docs"] += 1
    except Exception as e:
        emit("ZIP_ERROR", path=str(path), error=str(e))

def scan_pdf(path):
    exe = shutil_which("pdftotext")
    if not exe:
        emit("PDF_NOT_PARSED", path=str(path),
             reason="pdftotext not installed")
        return
    try:
        p = subprocess.run(
            [exe, str(path), "-"], capture_output=True, text=True,
            timeout=30
        )
        for n, line in enumerate(p.stdout.splitlines(), 1):
            if TERMS.search(line):
                record_match(path, "pdf", n, line)
    except Exception as e:
        emit("PDF_ERROR", path=str(path), error=str(e))

def shutil_which(name):
    from shutil import which
    return which(name)

def git_history(root):
    git = shutil_which("git")
    if not git:
        return
    try:
        p = subprocess.run(
            [git, "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5
        )
        if p.returncode:
            return
        repo = p.stdout.strip()
        if repo in git_history.seen:
            return
        git_history.seen.add(repo)
        counts["git_repos"] += 1
        log = subprocess.run(
            [git, "-C", repo, "log", "--all", "--date=iso-strict",
             "--format=%H %ad %an <%ae> %s%n%b"],
            capture_output=True, text=True, timeout=45
        )
        for n, line in enumerate(log.stdout.splitlines(), 1):
            if TERMS.search(line):
                record_match(repo, "git-history", n, line)
    except Exception as e:
        emit("GIT_ERROR", path=str(root), error=str(e))
git_history.seen = set()

def scan_file(path):
    try:
        st = path.stat(follow_symlinks=False)
        key = (st.st_dev, st.st_ino)
        if key in seen_files:
            return
        seen_files.add(key)
        counts["files_seen"] += 1

        name = path.name.lower()
        if name in SKIP_NAMES or any(x in name for x in
             ("private_key","seed_phrase","mnemonic","keystore")):
            counts["sensitive_skipped"] += 1
            emit("SENSITIVE_FILE_SKIPPED", path=str(path))
            return

        ext = path.suffix.lower()
        if ext in TEXT_EXT:
            scan_text(path)
        elif ext in (".db",".sqlite",".sqlite3"):
            scan_sqlite(path)
        elif ext in (".xlsx",".xlsm",".docx",".pptx",".odt"):
            scan_zip_document(path)
        elif ext == ".pdf":
            scan_pdf(path)
    except PermissionError:
        counts["access_errors"] += 1
    except Exception as e:
        emit("FILE_ERROR", path=str(path), error=str(e))

def scan_root(root):
    try:
        root = Path(root)
        if not root.exists() or not root.is_dir():
            return
        real = str(root.resolve())
        if real in seen_roots:
            return
        seen_roots.add(real)
        counts["roots_scanned"] += 1
        emit("ROOT_BEGIN", root=real)
        for base, dirs, files in os.walk(root, topdown=True,
                                         followlinks=False):
            dirs[:] = [
                d for d in dirs
                if d not in SKIP_DIRS
                and not (Path(base) / d).is_symlink()
            ]
            for name in files:
                scan_file(Path(base) / name)
        emit("ROOT_END", root=real)
    except PermissionError:
        counts["access_errors"] += 1
        emit("ROOT_DENIED", root=str(root))
    except Exception as e:
        emit("ROOT_ERROR", root=str(root), error=str(e))

def main():
    mounts = get_mounts()
    counts["mounts_seen"] = len(mounts)
    emit("AUDIT_START", device=os.uname().nodename,
         home=str(HOME), python=sys.version,
         report=str(REPORT), mount_count=len(mounts))

    for m in mounts:
        emit("MOUNT", **m, scanned=is_data_mount(m))

    roots = set()
    for m in mounts:
        if is_data_mount(m):
            roots.add(m["mount"])

    # Explicit known Termux and Android shared-storage locations.
    roots.update([
        str(HOME),
        str(HOME / "ArcaneXus"),
        str(HOME / "MorningStar_Drive"),
        str(HOME / "storage" / "shared"),
        "/storage/emulated/0",
        "/storage/6E2C-45C2",
        "/storage/6E2C-45C2/ArcaneXus_SD_Vault",
        "/sdcard",
    ])

    for root in sorted(roots, key=len):
        scan_root(root)

    emit("AUDIT_END", **counts)
    with SUMMARY.open("w", encoding="utf-8") as f:
        json.dump({
            "generated": datetime.now().astimezone().isoformat(),
            "report": str(REPORT),
            "csv": str(CSVFILE),
            "counts": counts,
            "mounts": mounts,
            "roots_scanned": sorted(seen_roots),
            "git_repositories": sorted(git_history.seen)
        }, f, indent=2)

    # Flatten evidence to CSV for review.
    with CSVFILE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "time","kind","path","source","line","evidence",
            "root","mount","filesystem","source","error"
        ], extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow(row)

    print("\n===== MOUNT AUDIT COMPLETE =====")
    print(json.dumps(counts, indent=2))
    print("\n===== MOUNT POINTS =====")
    for m in mounts:
        print(f'{m["filesystem"]:12} {m["mount"]}  '
              f'{"SCANNED" if is_data_mount(m) else "INVENTORIED ONLY"}')
    print("\n===== REPORT FILES =====")
    print(REPORT)
    print(SUMMARY)
    print(CSVFILE)

if __name__ == "__main__":
    main()
