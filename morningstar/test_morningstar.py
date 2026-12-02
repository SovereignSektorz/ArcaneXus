import contextlib
import datetime as dt
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).with_name("morningstar.py")
SPEC = importlib.util.spec_from_file_location("morningstar_cli", MODULE)
ms = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ms)

class MorningStarCliTests(unittest.TestCase):
    def test_sunrise_returns_local_timezone_aware_datetime(self):
        result = ms.sunrise(dt.date(2026, 6, 21), 40.7128, -74.0060)
        self.assertIsNotNone(result)
        self.assertIsNotNone(result.tzinfo)
        self.assertEqual(result.date(), dt.date(2026, 6, 21))
        self.assertTrue(4 <= result.hour <= 9)

    def test_polar_night_has_no_sunrise(self):
        result = ms.sunrise(dt.date(2026, 12, 21), 89.0, 0.0)
        self.assertIsNone(result)

    def test_threat_config_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            old_dir, old_config = ms.CONFIG_DIR, ms.CONFIG
            try:
                ms.CONFIG_DIR = Path(d)
                ms.CONFIG = Path(d) / "config.json"
                ms.save_config({"threat": "stirring"})
                self.assertEqual(ms.config()["threat"], "stirring")
            finally:
                ms.CONFIG_DIR, ms.CONFIG = old_dir, old_config

    def test_confess_appends_private_jsonl(self):
        with tempfile.TemporaryDirectory() as d:
            old_state, old_file = ms.STATE_DIR, ms.CONFESSIONS
            try:
                ms.STATE_DIR = Path(d)
                ms.CONFESSIONS = Path(d) / "confessions.jsonl"
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(ms.confess("test entry"), 0)
                row = json.loads(ms.CONFESSIONS.read_text().strip())
                self.assertEqual(row["operator"], "SurDemise")
                self.assertEqual(row["text"], "test entry")
            finally:
                ms.STATE_DIR, ms.CONFESSIONS = old_state, old_file

if __name__ == "__main__":
    unittest.main()
