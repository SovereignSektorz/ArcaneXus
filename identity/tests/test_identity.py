import importlib.util
import io
import json
import pathlib
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profile.json"
CLI = ROOT / "bin" / "anx-identity"
spec = importlib.util.spec_from_file_location("anx_state_sync", ROOT / "state_sync.py")
state_sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(state_sync)

class IdentityProfileTests(unittest.TestCase):
    def test_profile_identity_and_authority_boundary(self):
        data = json.loads(PROFILE.read_text())
        self.assertEqual(data["identity"]["legal_name"], "Michael Sandford")
        self.assertEqual(data["identity"]["handle"], "SurDemise")
        self.assertEqual(data["identity"]["canonical_id"], "SOV-MS-001")
        self.assertEqual(data["archetype"]["role_designation"], "Warlock God")
        self.assertFalse(data["archetype"]["grants_system_privileges"])
        self.assertFalse(data["companion"]["model_output_is_authority"])
        self.assertEqual(data["platform"]["system"], "ArcaneXus Linux Edge")
        self.assertTrue(data["platform"]["portable"])
        self.assertTrue(data["security"]["fail_closed"])

    def test_status_command(self):
        result = subprocess.run([sys.executable, str(CLI), "status"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Michael Sandford", result.stdout)
        self.assertIn("MorningStar", result.stdout)
        self.assertIn("ArcaneXus Linux Edge", result.stdout)

    def test_login_requires_local_interactive_confirmation(self):
        result = subprocess.run([sys.executable, str(CLI), "login"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 5)
        self.assertIn("INTERACTIVE_TERMINAL_REQUIRED", result.stdout)

    def test_backup_requires_local_interactive_passphrase(self):
        result = subprocess.run([sys.executable, str(CLI), "backup"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(result.returncode, 5)
        self.assertIn("INTERACTIVE_TERMINAL_REQUIRED", result.stdout)

    def test_restore_rejects_path_traversal(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            item = tarfile.TarInfo("../escape")
            item.size = 0
            tf.addfile(item, io.BytesIO(b""))
        buf.seek(0)
        with tarfile.open(fileobj=buf, mode="r:") as tf:
            with self.assertRaises(ValueError):
                state_sync._valid_members(tf)

    def test_restore_rejects_symlinks(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            item = tarfile.TarInfo("ArcaneXus/escape")
            item.type = tarfile.SYMTYPE
            item.linkname = "../../outside"
            tf.addfile(item)
        buf.seek(0)
        with tarfile.open(fileobj=buf, mode="r:") as tf:
            with self.assertRaises(ValueError):
                state_sync._valid_members(tf)

    def test_snapshot_copy_skips_keys_and_symlinks(self):
        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            source, target = base / "source", base / "target"
            source.mkdir()
            (source / "notes.txt").write_text("state")
            (source / "private.key").write_text("must-not-copy")
            (source / "link.txt").symlink_to(source / "notes.txt")
            copied = state_sync._safe_copy_tree(source, target)
            self.assertEqual(copied, 1)
            self.assertTrue((target / "notes.txt").is_file())
            self.assertFalse((target / "private.key").exists())
            self.assertFalse((target / "link.txt").exists())

if __name__ == "__main__":
    unittest.main()
