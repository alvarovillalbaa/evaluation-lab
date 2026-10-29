"""T2: a rejected preflight must prevent any installation or receipt."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class InstallGuardTests(unittest.TestCase):
    def test_guard_rejection_stops_before_sources_downloads_or_environment(self):
        with tempfile.TemporaryDirectory(prefix="ai01-guard-fixture-") as directory:
            root = Path(directory)
            guard = root / "denied_guard.py"
            guard.write_text("raise SystemExit(2)\n")
            receipt = root / "receipt.json"
            result = subprocess.run([sys.executable, ROOT / "scripts/check_fresh_install.py",
                "--contracts-repo", root / "nonexistent-source", "--storage-guard", guard,
                "--receipt", receipt], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(receipt.exists())
            self.assertNotIn("Building task-owned", result.stdout)
            self.assertEqual(set(root.iterdir()), {guard})
