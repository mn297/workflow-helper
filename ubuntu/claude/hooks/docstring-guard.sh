#!/usr/bin/env bash
# Pass a Write or Edit event to the docstring rules hook only when it touches a Python file.
#
# Every other file exits here without starting Python. The match runs on the raw event JSON,
# so a stray ".py"" inside file content only costs one Python start; push_hook.py checks the
# path again. python3 exits 2 when the script is missing, and Claude Code reads exit 2 as a
# blocking error, so a missing script exits 0 here instead.

in=$(cat)
case "$in" in
  *'.py"'* | *'.pyi"'*) ;;
  *) exit 0 ;;
esac

script="$HOME/.claude/skills/writing-docstring-summaries/push_hook.py"
[ -f "$script" ] || exit 0
printf '%s' "$in" | python3 -I "$script"
