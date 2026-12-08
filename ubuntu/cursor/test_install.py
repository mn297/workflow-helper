"""Tests for install.py: run it against a fake home and check each IDE's User folder.

Run: python3 -m unittest discover -s ubuntu/cursor -p 'test_*.py'
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP = "terminal.integrated.commandsToSkipShell"


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.user = self.home / ".config" / "Antigravity IDE" / "User"
        self.user.mkdir(parents=True)

    def run_install(self, *names):
        env = {**os.environ, "HOME": str(self.home)}
        return subprocess.run(
            [sys.executable, HERE / "install.py", *names], env=env, capture_output=True, text=True, check=True
        ).stdout

    def test_copies_keys_and_merges_plain_settings(self):
        (self.user / "settings.json").write_text(json.dumps({"a": 1, SKIP: ["mine"]}))
        self.run_install()
        self.assertEqual((self.user / "keybindings.json").read_text(), (HERE / "keybindings.json").read_text())
        settings = json.loads((self.user / "settings.json").read_text())
        self.assertEqual(settings["a"], 1)
        self.assertEqual(settings[SKIP][0], "mine")
        self.assertIn("workbench.action.toggleSidebarVisibility", settings[SKIP])
        self.assertEqual(len(list(self.user.glob("settings.json.bak-*"))), 1)
        self.assertFalse((self.home / ".config" / "Cursor").exists(), "only detected IDEs by default")
        self.assertIn("already current", self.run_install("antigravity"))

    def test_leaves_settings_with_comments_alone(self):
        text = '{\n    // keep me\n    "url": "https://x.org",\n}\n'
        (self.user / "settings.json").write_text(text)
        out = self.run_install()
        self.assertEqual((self.user / "settings.json").read_text(), text)
        self.assertIn("merge by hand", out)
        self.assertNotIn('"url"', out)


if __name__ == "__main__":
    unittest.main()
