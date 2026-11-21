"""Round-trip tests for sync.py: capture a fake home into a fake repo, then install it into a second home.

Run: python3 -m unittest discover -s ubuntu/claude -p 'test_*.py'
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def write_json(path: Path, obj) -> Path:
    return write(path, json.dumps(obj, indent=2))


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        # A repo with the same layout as workflow-helper: ubuntu/claude/sync.py and skills/install.sh.
        self.repo = self.tmp / "repo"
        self.claude_src = self.repo / "ubuntu" / "claude"
        self.claude_src.mkdir(parents=True)
        shutil.copy(HERE / "sync.py", self.claude_src / "sync.py")
        write(self.repo / "skills" / "install.sh", textwrap.dedent("""\
            #!/usr/bin/env bash
            set -euo pipefail
            ROOT="$(cd "$(dirname "$0")" && pwd)"
            mkdir -p ~/.agents/skills ~/.claude/skills
            for skill_md in "$ROOT"/*/SKILL.md; do
            	s="$(basename "$(dirname "$skill_md")")"
            	for d in ~/.agents/skills ~/.claude/skills; do ln -sfn "$ROOT/$s" "$d/$s"; done
            done
            """))
        write(self.repo / "skills" / "mn-old" / "SKILL.md", "name: mn-old\n")
        self.home = self.tmp / "home"
        self.make_live_home(self.home)
        # Fake CLIs log their arguments, so install never touches the real Claude setup.
        self.bin = self.tmp / "bin"
        self.calls = self.tmp / "calls.log"
        for name in ("claude", "npx", "uv"):
            write(self.bin / name, f'#!/bin/sh\necho "{name} $*" >> "{self.calls}"\n').chmod(0o755)

    def make_live_home(self, home: Path):
        c = home / ".claude"
        write_json(c / "settings.json", {
            "model": "opus",
            "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": f"bash {home}/.claude/hooks/caveman.sh session"}]}]},
            "statusLine": {"type": "command", "command": f"bash {home}/.claude/statusline-command.sh"},
            "enabledPlugins": {"ponytail@ponytail": True, "pstack@cursor-plugins": False, "latex@local-mkt": False,
                               "pyright-lsp@claude-plugins-official": True},
            "extraKnownMarketplaces": {
                "ponytail": {"source": {"source": "github", "repo": "D/ponytail"}},
                "local-mkt": {"source": {"source": "directory", "path": f"{home}/stuff"}},
            },
            "pluginConfigs": {"latex@local-mkt": {"options": {}}},
        })
        write_json(c / "plugins" / "known_marketplaces.json", {
            "claude-plugins-official": {"source": {"source": "github", "repo": "anthropics/claude-plugins-official"}},
            "ponytail": {"source": {"source": "github", "repo": "D/ponytail"}},
            "cursor-plugins": {"source": {"source": "github", "repo": "cursor/plugins"}},
            "local-mkt": {"source": {"source": "directory", "path": f"{home}/stuff"}},
        })
        write(c / "hooks" / "caveman.sh", "#!/bin/bash\necho caveman\n")
        write(c / "statusline-command.sh", "#!/bin/bash\necho status\n")
        write(c / "commands" / "note.md", "Write a note.\n")
        write(c / ".caveman-active", "off\n")
        write(c / "skills" / "mn-new" / "SKILL.md", "name: mn-new\n")
        write(c / "skills" / "synced" / "bucket" / "SKILL.md", "account skill\n")
        (c / "skills" / "mn-old").symlink_to(self.repo / "skills" / "mn-old")
        write(home / ".agents" / "skills" / "simple-english" / "SKILL.md", "name: simple-english\n")
        (c / "skills" / "simple-english").symlink_to(home / ".agents" / "skills" / "simple-english")
        write(home / ".agents" / "skills" / "hf-cli" / "SKILL.md", "name: hf-cli\n")
        (c / "skills" / "hf-cli").symlink_to(home / ".agents" / "skills" / "hf-cli")
        write_json(home / ".agents" / ".skill-lock.json", {"skills": {"simple-english": {"source": "A/SimpleEnglish"}}})
        tool = write(home / ".local" / "share" / "uv" / "tools" / "zotero-mcp-server" / "bin" / "zotero-mcp", "#!/bin/sh\n")
        write_json(home / ".claude.json", {"mcpServers": {
            "context7": {"type": "http", "url": "https://x", "headers": {"Authorization": "Bearer ctx7sk-secret"}},
            "zotero": {"type": "stdio", "command": str(tool), "args": ["serve"], "env": {"ZOTERO_LOCAL": "true"}},
        }})

    def run_sync(self, home: Path, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "HOME": str(home), "PATH": f"{self.bin}:{os.environ['PATH']}"}
        return subprocess.run([sys.executable, str(self.claude_src / "sync.py"), *args],
                              env=env, capture_output=True, text=True, timeout=60)

    def test_capture_writes_portable_files_and_adopts_local_skills(self):
        done = self.run_sync(self.home, "capture")
        self.assertEqual(done.returncode, 0, done.stderr)
        settings_text = (self.claude_src / "settings.json").read_text()
        self.assertNotIn(str(self.home), settings_text)
        settings = json.loads(settings_text)
        self.assertEqual(settings["statusLine"]["command"], "bash $HOME/.claude/statusline-command.sh")
        self.assertNotIn("local-mkt", settings["extraKnownMarketplaces"])
        self.assertNotIn("latex@local-mkt", settings["enabledPlugins"])
        self.assertNotIn("latex@local-mkt", settings["pluginConfigs"])
        setup = json.loads((self.claude_src / "setup.json").read_text())
        self.assertEqual(setup["marketplaces"], {
            "claude-plugins-official": "anthropics/claude-plugins-official", "cursor-plugins": "cursor/plugins",
            "ponytail": "D/ponytail"})
        self.assertEqual(setup["npx_skills"], {"simple-english": "A/SimpleEnglish"})
        self.assertNotIn("context7", setup["mcp_servers"])  # it holds a key
        self.assertEqual(setup["mcp_servers"]["zotero"]["uv_tool"], "zotero-mcp-server")
        self.assertEqual(setup["mcp_servers"]["zotero"]["config"]["command"], "$HOME/.local/bin/zotero-mcp")
        self.assertEqual(setup["mode_files"], {".caveman-active": "off\n"})
        self.assertEqual((self.claude_src / "hooks" / "caveman.sh").read_text(), "#!/bin/bash\necho caveman\n")
        self.assertTrue((self.claude_src / "commands" / "note.md").exists())
        # Local-only skills move into the repo and come back as links; account skills stay put.
        for name in ("mn-new", "hf-cli"):
            self.assertTrue((self.repo / "skills" / name / "SKILL.md").exists(), name)
            self.assertTrue((self.home / ".claude" / "skills" / name).is_symlink(), name)
        self.assertFalse((self.home / ".claude" / "skills" / "synced").is_symlink())
        self.assertFalse((self.repo / "skills" / "synced").exists())
        self.assertIn("context7", done.stdout)

    def test_capture_refuses_an_email_or_a_secret_and_writes_nothing(self):
        for key, value in (("attribution", {"commit": "Co-authored-by: someone@example.com"}),
                           ("env", {"GITHUB_TOKEN": "ghp_abc"})):
            settings_path = self.home / ".claude" / "settings.json"
            settings = json.loads(settings_path.read_text())
            write_json(settings_path, {**settings, key: value})
            done = self.run_sync(self.home, "capture")
            self.assertEqual(done.returncode, 2, done.stdout)
            self.assertFalse((self.claude_src / "settings.json").exists())
            self.assertNotIn("ghp_abc", done.stderr)
            write_json(settings_path, settings)

    def test_install_rebuilds_the_setup_in_an_empty_home(self):
        self.assertEqual(self.run_sync(self.home, "capture").returncode, 0)
        fresh = self.tmp / "fresh"
        fresh.mkdir()
        dry = self.run_sync(fresh, "install", "--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertFalse((fresh / ".claude").exists())
        self.assertFalse(self.calls.exists())
        self.assertIn("claude plugin install ponytail@ponytail", dry.stdout)

        done = self.run_sync(fresh, "install")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        calls = self.calls.read_text().splitlines()
        for expected in (
            "claude plugin marketplace add D/ponytail",
            "claude plugin marketplace add anthropics/claude-plugins-official",
            "claude plugin install ponytail@ponytail",
            "claude plugin install pstack@cursor-plugins",
            "npx -y skills add A/SimpleEnglish -g -y --skill simple-english --agent claude-code",
            "uv tool install zotero-mcp-server",
        ):
            self.assertIn(expected, calls)
        mcp = next(c for c in calls if c.startswith("claude mcp add-json"))
        self.assertIn(f"{fresh}/.local/bin/zotero-mcp", mcp)
        c = fresh / ".claude"
        settings = json.loads((c / "settings.json").read_text())
        self.assertEqual(settings["statusLine"]["command"], f"bash {fresh}/.claude/statusline-command.sh")
        self.assertEqual(settings["enabledPlugins"]["pstack@cursor-plugins"], False)
        for name in ("hooks/caveman.sh", "statusline-command.sh", "commands/note.md"):
            self.assertTrue((c / name).is_symlink(), name)
            self.assertEqual((c / name).resolve(), (self.claude_src / name).resolve())
        self.assertEqual((c / ".caveman-active").read_text(), "off\n")
        self.assertTrue((c / "skills" / "mn-new").is_symlink())

    def test_install_keeps_local_settings_the_repo_does_not_name(self):
        self.assertEqual(self.run_sync(self.home, "capture").returncode, 0)
        fresh = self.tmp / "fresh"
        local = {"source": {"source": "directory", "path": "/x"}}
        write_json(fresh / ".claude" / "settings.json", {
            "theme": "light", "model": "sonnet",
            "extraKnownMarketplaces": {"mine": local}, "enabledPlugins": {"tool@mine": True, "ponytail@ponytail": False},
        })
        self.assertEqual(self.run_sync(fresh, "install").returncode, 0)
        settings = json.loads((fresh / ".claude" / "settings.json").read_text())
        self.assertEqual((settings["theme"], settings["model"]), ("light", "opus"))
        self.assertEqual(settings["extraKnownMarketplaces"]["mine"], local)
        self.assertEqual(settings["enabledPlugins"]["tool@mine"], True)
        self.assertEqual(settings["enabledPlugins"]["ponytail@ponytail"], True)  # the repo wins

    def test_install_dry_run_on_the_captured_machine_writes_no_settings(self):
        self.assertEqual(self.run_sync(self.home, "capture").returncode, 0)
        dry = self.run_sync(self.home, "install", "--dry-run")
        self.assertNotIn("settings.json", dry.stdout)


if __name__ == "__main__":
    unittest.main()
