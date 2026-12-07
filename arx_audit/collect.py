import hashlib
import pathlib
import shutil
import subprocess
from .schema import Observation

def storage(cfg):
    path = cfg.get("path", "/data")
    try:
        u = shutil.disk_usage(path)
        pct = u.used / u.total * 100 if u.total else 0.0
        return Observation("storage.used_pct", "fail" if pct >= 90 else "pass",
            f"{pct:.1f}", f"disk_usage {path}: used={u.used} total={u.total} free={u.free}",
            f"shutil.disk_usage:{path}", "pct")
    except Exception as exc:
        return Observation("storage.used_pct", "error", "unavailable", repr(exc), f"disk_usage:{path}")

def untracked_source(cfg):
    repo = cfg["repo"]
    cmd = ["git", "-C", repo, "ls-files", "--others", "--ignored", "--exclude-standard"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=30)
        paths = [line for line in r.stdout.splitlines()
                 if line.lower().endswith((".py", ".ts", ".tsx", ".js", ".jsx", ".sql", ".rs", ".go", ".sh"))]
        sample = "\\n".join(paths[:40]) or "(none)"
        return Observation("source.untracked", "fail" if paths else "pass", str(len(paths)),
            f"count={len(paths)}; sample\\n{sample}", "git ls-files --others --ignored --exclude-standard", "files")
    except Exception as exc:
        return Observation("source.untracked", "error", "unavailable", repr(exc), f"git:{repo}")

def apk_sha(cfg):
    path = pathlib.Path(cfg["apk"]).expanduser()
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        size = path.stat().st_size
        return Observation("aihub.apk_sha", "unknown", digest,
            f"path={path}; size={size}; sha256={digest}; artifact-only, install not implied", str(path), "sha256")
    except Exception as exc:
        return Observation("aihub.apk_sha", "error", "unavailable", repr(exc), str(path))

def installed_apk_sha(cfg):
    package = cfg["package"]
    try:
        r = subprocess.run(["/system/bin/pm", "path", package], capture_output=True,
                           text=True, timeout=15)
        paths = [line.partition(":")[2].strip() for line in r.stdout.splitlines()
                 if line.startswith("package:")]
        if r.returncode != 0 or not paths:
            return Observation("aihub.installed_apk_sha", "unknown", "package-path-unavailable",
                f"exit={r.returncode}; stdout={r.stdout[:500]}; stderr={r.stderr[:500]}",
                f"/system/bin/pm path {package}")
        path = pathlib.Path(paths[0])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        size = path.stat().st_size
        return Observation("aihub.installed_apk_sha", "unknown", digest,
            f"path={path}; size={size}; sha256={digest}; artifact comparison required",
            f"/system/bin/pm path {package}", "sha256")
    except Exception as exc:
        return Observation("aihub.installed_apk_sha", "error", "unavailable", repr(exc),
                           f"/system/bin/pm path {package}")

def artifact_identity(cfg):
    package = cfg["package"]
    downloaded = pathlib.Path(cfg["apk"]).expanduser()
    try:
        r = subprocess.run(["/system/bin/pm", "path", package], capture_output=True,
                           text=True, timeout=15, check=True)
        installed_paths = [line.partition(":")[2].strip() for line in r.stdout.splitlines()
                           if line.startswith("package:")]
        if not installed_paths:
            return Observation("aihub.artifact_identity", "unknown", "installed-path-unavailable",
                r.stdout[:1000] or r.stderr[:1000], f"/system/bin/pm path {package}")
        installed = pathlib.Path(installed_paths[0])
        downloaded_hash = hashlib.sha256(downloaded.read_bytes()).hexdigest()
        installed_hash = hashlib.sha256(installed.read_bytes()).hexdigest()
        same = downloaded_hash == installed_hash
        return Observation("aihub.artifact_identity", "pass" if same else "fail",
            "identical" if same else "different",
            f"downloaded={downloaded}; sha256={downloaded_hash}; installed={installed}; sha256={installed_hash}",
            f"SHA-256 comparison: downloaded APK vs installed base.apk")
    except Exception as exc:
        return Observation("aihub.artifact_identity", "unknown", "comparison-unavailable",
                           repr(exc), f"pm path + SHA-256 for {package}")

def installed_version(cfg):
    package = cfg["package"]
    source = f"/system/bin/pm list packages --show-versioncode -f -i {package}"
    try:
        r = subprocess.run(["/system/bin/pm", "list", "packages", "--show-versioncode",
                            "-f", "-i", package], capture_output=True, text=True, timeout=15)
        line = next((line.strip() for line in r.stdout.splitlines()
                     if line.startswith("package:") and f"={package}" in line), None)
        code = next((part for part in (line or "").split() if part.startswith("versionCode:")), None)
        if r.returncode != 0:
            status, value = "unknown", "query-unavailable"
        elif line and code:
            status, value = "pass", code.split(":", 1)[1]
        elif line:
            status, value = "pass", "installed-version-code-unavailable"
        else:
            status, value = "unknown", "package-not-confirmed"
        evidence = f"exit={r.returncode}; {line or 'package not listed'}; stderr={r.stderr[:500]}"
        return Observation("aihub.installed", status, value, evidence, source)
    except Exception as exc:
        return Observation("aihub.installed", "unknown", "query-unavailable", repr(exc), source)

COLLECTORS = {"storage": storage, "untracked_source": untracked_source,
              "apk_sha": apk_sha, "installed_apk_sha": installed_apk_sha,
              "artifact_identity": artifact_identity, "installed_version": installed_version}

def collect_all(cfg):
    return [fn(cfg) for fn in COLLECTORS.values()]
