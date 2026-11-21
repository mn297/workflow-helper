#!/bin/bash
# Claude Code status line.
# Format: <model> <effort> | <tokens>/<window> | 5h:<pct>% | <branch> | <n> changed

input=$(cat)

model=$(echo "$input" | jq -r '.model.display_name // empty')
cwd=$(echo "$input" | jq -r '.workspace.current_dir // empty')
# Current context size, matching /context: last API call's input + cache
# reads/writes + output. Right after a compaction current_usage is null; then
# fall back to used_percentage * window, else show nothing (never stale totals).
tokens=$(echo "$input" | jq -r '
  (.context_window.current_usage) as $u
  | if $u != null then
      (($u.input_tokens // 0) + ($u.cache_creation_input_tokens // 0)
       + ($u.cache_read_input_tokens // 0) + ($u.output_tokens // 0))
    elif .context_window.used_percentage != null and .context_window.context_window_size != null then
      (.context_window.used_percentage * .context_window.context_window_size / 100 | round)
    else empty end')
window=$(echo "$input" | jq -r '.context_window.context_window_size // empty')
effort=$(echo "$input" | jq -r '.effort.level // empty')
five_pct=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')

# Save the session's effort for the subagent rows, which get no effort when a
# subagent has none of its own.
session=$(echo "$input" | jq -r '.session_id // empty')
if [ -n "$session" ] && [ -n "$effort" ]; then
  mkdir -p "$HOME/.cache/claude-statusline"
  printf '%s' "$effort" > "$HOME/.cache/claude-statusline/effort-$session"
fi

# 45231 -> 45.2k ; 1000000 -> 1M
human() {
  echo "$1" | jq -r '
    def trim: tostring | if test("\\.0$") then .[:-2] else . end;
    if . >= 1000000 then ((./1000000*10|round)/10 | trim) + "M"
    elif . >= 1000 then ((./1000*10|round)/10 | trim) + "k"
    else tostring end'
}

branch=""
changes=""
if [ -n "$cwd" ] && git --no-optional-locks -C "$cwd" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  branch=$(git --no-optional-locks -C "$cwd" branch --show-current 2>/dev/null)
  nchg=$(git --no-optional-locks -C "$cwd" status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  if [ -n "$nchg" ] && [ "$nchg" != "0" ]; then
    changes="$nchg changed"
  fi
fi

CYAN=$'\033[2;36m'
GRAY=$'\033[2;90m'
MAGENTA=$'\033[2;35m'
YELLOW=$'\033[2;33m'
GREEN=$'\033[2;32m'
RED=$'\033[2;31m'
RESET=$'\033[0m'
SEP=" ${GRAY}|${RESET} "

# model + effort, one segment
name="$model"
if [ -n "$effort" ]; then
  name="${name:+$name }$(echo "$effort" | tr '[:upper:]' '[:lower:]')"
fi
line="${CYAN}${name}${RESET}"

# tokens / window
if [ -n "$tokens" ]; then
  ctx="$(human "$tokens")"
  if [ -n "$window" ] && [ "$window" != "null" ]; then
    ctx="${ctx}/$(human "$window")"
  fi
  line="${line}${SEP}${GRAY}${ctx}${RESET}"
elif [ -n "$window" ] && [ "$window" != "null" ]; then
  line="${line}${SEP}${GRAY}-/$(human "$window")${RESET}"
fi

# 5h rate limit
if [ -n "$five_pct" ]; then
  fi_pct=$(printf "%.0f" "$five_pct")
  fc="$GREEN"
  if [ "$fi_pct" -ge 70 ]; then fc="$YELLOW"; fi
  if [ "$fi_pct" -ge 90 ]; then fc="$RED"; fi
  line="${line}${SEP}${fc}5h:${fi_pct}%${RESET}"
fi

if [ -n "$branch" ]; then
  line="${line}${SEP}${MAGENTA}${branch}${RESET}"
fi

if [ -n "$changes" ]; then
  line="${line}${SEP}${YELLOW}${changes}${RESET}"
fi

printf '%s' "$line"
