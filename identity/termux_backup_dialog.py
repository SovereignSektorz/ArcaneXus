#!/usr/bin/env python3
"""Open Termux's native password dialog and feed age through a private PTY."""
import json
import os
import pty
import select
import subprocess
import sys
import time

dialog = subprocess.run(
    ["termux-dialog", "text", "-p", "-t", "ArcaneXus encrypted MorningStar backup",
     "-i", "Enter a strong backup passphrase"],
    capture_output=True, text=True, timeout=180
)
if dialog.returncode:
    print("PASSWORD_DIALOG_FAILED: check that Termux:API is installed and available.")
    raise SystemExit(20)
try:
    response = json.loads(dialog.stdout)
    passphrase = response.get("text", "")
    code = response.get("code", 0)
except (ValueError, AttributeError):
    print("PASSWORD_DIALOG_INVALID_RESPONSE")
    raise SystemExit(21)
if code != -1 or not isinstance(passphrase, str) or not passphrase:
    print("BACKUP_CANCELLED: no passphrase entered; no backup was uploaded.")
    raise SystemExit(0)
if "\n" in passphrase or "\r" in passphrase or len(passphrase) < 12:
    print("PASSPHRASE_REJECTED: use at least 12 characters and no line breaks.")
    raise SystemExit(22)

pid, fd = pty.fork()
if pid == 0:
    os.execvp("anx-identity", ["anx-identity", "backup"])

sent = 0
buffer = b""
last_activity = time.monotonic()
try:
    while True:
        ready, _, _ = select.select([fd], [], [], 1.0)
        if ready:
            try:
                chunk = os.read(fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            os.write(1, chunk)
            buffer = (buffer + chunk)[-4096:]
            low = buffer.lower()
            if b"passphrase" in low and sent < 2:
                # Wait for the prompt to finish before supplying the dialog value.
                time.sleep(0.15)
                os.write(fd, passphrase.encode("utf-8") + b"\n")
                sent += 1
                buffer = b""
            last_activity = time.monotonic()
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            break
        if time.monotonic() - last_activity > 180:
            print("\nBACKUP_TIMEOUT: terminating the waiting backup process.")
            os.kill(pid, 15)
            _, status = os.waitpid(pid, 0)
            raise SystemExit(23)
    try:
        _, status = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        status = 0
finally:
    try:
        os.close(fd)
    except OSError:
        pass
    passphrase = ""
    response = None
if os.WIFEXITED(status):
    raise SystemExit(os.WEXITSTATUS(status))
raise SystemExit(24)
