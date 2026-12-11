"""PreToolUse hook for Bash: refuse a recursive grep and point Claude at rg.

In Claude's shell, `grep` runs the ugrep built into the claude binary, which honors only .gitignore.
rg also honors .ignore, .rgignore, .git/info/exclude and the global git excludes, so a folder that a
repo hides with `.ignore` (such as docs/archive/) stays out of the search.

Pipe filters (`ls | grep x`) and greps over named files pass: ignore files never apply to them.
Any input the hook cannot read passes too, so a hook bug never blocks a command.
"""

import json
import os
import re
import sys

# A newline, ;, &, &&, |, ||, ( or $( and a backtick each start a new command.
SEPARATOR = re.compile(r"\n|;|&&?|\|\|?|\$?\(|`")
# Words that run the word after them as the command.
PREFIXES = {"builtin", "command", "env", "exec", "nice", "nohup", "sudo", "time", "xargs"}
GREP = re.compile(r"[ef]?grep")
SHORT_RECURSIVE = re.compile(r"-[A-Za-z0-9]*[rR][A-Za-z0-9]*")  # -r, -R, -rn, -iRl
LONG_RECURSIVE = {"--recursive", "--dereference-recursive", "--directories=recurse"}

REASON = (
    "Use rg instead of a recursive grep. In this shell grep runs ugrep, which honors only .gitignore; "
    "rg also honors .ignore, .rgignore and git excludes, which hide folders such as docs/archive/. "
    "To search ignored files on purpose, use rg -u (add a second -u for hidden files)."
)


def grep_args(segment: str) -> list[str] | None:
    """Return the arguments of the grep this command runs, or None when it runs something else."""
    words = segment.split()
    while words:
        if words[0] in PREFIXES or ("=" in words[0] and not words[0].startswith("-")):
            words.pop(0)  # `command grep`, `LC_ALL=C grep`
        elif words[0] == "timeout":
            words.pop(0)
            while words and words[0].startswith("-"):
                words.pop(0)
            words = words[1:]  # the duration
        else:
            break
    if words and GREP.fullmatch(os.path.basename(words[0].lstrip("\\"))):
        return words[1:]
    return None


def is_recursive(args: list[str]) -> bool:
    for i, arg in enumerate(args):
        if arg == "--":
            return False  # what follows is a pattern or a file, never a flag
        if arg in LONG_RECURSIVE or SHORT_RECURSIVE.fullmatch(arg):
            return True
        if arg in ("-d", "--directories") and args[i + 1 : i + 2] == ["recurse"]:
            return True
    return False


def runs_recursive_grep(command: str) -> bool:
    command = command.replace("\\\n", " ")  # join continued lines
    return any(is_recursive(args) for seg in SEPARATOR.split(command) if (args := grep_args(seg)) is not None)


def main() -> None:
    try:
        command = json.load(sys.stdin)["tool_input"]["command"]
        blocked = isinstance(command, str) and runs_recursive_grep(command)
    except Exception:
        return
    if blocked:
        decision = {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": REASON}
        print(json.dumps({"hookSpecificOutput": decision}))


if __name__ == "__main__":
    main()
