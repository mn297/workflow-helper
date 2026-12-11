"""Tests for hooks/rg-not-grep.py: feed it Bash tool calls on stdin, the way Claude Code does.

Run: python3 -m unittest discover -s ubuntu/claude -p 'test_*.py'
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent / "hooks" / "rg-not-grep.py"

DENIED = [
    "grep -rn foo .",
    "grep -R foo src",
    "grep -inr foo .",
    "grep --recursive foo .",
    "grep -d recurse foo .",
    "cd src && grep -rl foo .",
    "ls\ngrep -r foo .",
    "grep foo \\\n  -r .",
    "command grep -r foo .",
    "LC_ALL=C grep -r foo .",
    "timeout 30 grep -r foo .",
    "/usr/bin/grep -r foo .",
    "egrep -r 'a|b' .",
    "echo $(grep -rl foo .)",
    "find . -name '*.py' | xargs grep -r foo",
]

PASSED = [
    "ls | grep foo",
    "grep -n foo file.txt",
    "grep -E 'a|b' file.txt",
    "grep -- -r file.txt",
    "rg -n foo",
    "git grep -n foo",
    "echo 'grep -r foo .'",
    "cat file | grep -v bar",
]


def run_hook(stdin: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(HOOK)], input=stdin, capture_output=True, text=True, timeout=10)


def bash_call(command) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})


class RgNotGrepTest(unittest.TestCase):
    def test_denies_recursive_grep(self):
        for command in DENIED:
            with self.subTest(command=command):
                result = run_hook(bash_call(command))
                self.assertEqual(result.returncode, 0, result.stderr)
                decision = json.loads(result.stdout)["hookSpecificOutput"]
                self.assertEqual(decision["hookEventName"], "PreToolUse")
                self.assertEqual(decision["permissionDecision"], "deny")
                self.assertIn("rg", decision["permissionDecisionReason"])

    def test_passes_everything_else(self):
        for command in PASSED:
            with self.subTest(command=command):
                result = run_hook(bash_call(command))
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_unreadable_input_passes(self):
        for stdin in ("not json", "{}", bash_call(None), bash_call(["grep", "-r"])):
            with self.subTest(stdin=stdin):
                result = run_hook(stdin)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
