#!/bin/bash
# Claude Code subagent status line.
# Format: <name> <model> <effort> | <tokens>/<window> (<pct>%) | <status> <elapsed>
# A subagent with no effort of its own shows the session's, saved by the main
# status line, as ~<level>.
# Reads one JSON object on stdin and writes one {"id","content"} JSON line per task.
# Drops any segment whose field is missing. Truncates the name to fit `columns`.

input=$(cat)
now=$(date +%s)
session=$(echo "$input" | jq -r '.session_id // empty')
inherited=""
if [ -n "$session" ] && [ -f "$HOME/.cache/claude-statusline/effort-$session" ]; then
  inherited=$(cat "$HOME/.cache/claude-statusline/effort-$session")
fi

echo "$input" | jq -c --argjson now "$now" --arg inherited "$inherited" '
  def human:
    def trim: tostring | if test("\\.0$") then .[:-2] else . end;
    if . >= 1000000 then ((./1000000*10|round)/10 | trim) + "M"
    elif . >= 1000 then ((./1000*10|round)/10 | trim) + "k"
    else tostring end;
  def elapsed:
    if . < 60 then "\(.)s"
    elif . < 3600 then "\(. / 60 | floor)m\(. % 60 | tostring | if length < 2 then "0" + . else . end)s"
    else "\(. / 3600 | floor)h\((. % 3600) / 60 | floor | tostring | if length < 2 then "0" + . else . end)m" end;

  "\u001b[0m" as $R
  | "\u001b[2;36m" as $CYAN | "\u001b[2;90m" as $GRAY
  | "\u001b[2;32m" as $GREEN | "\u001b[2;33m" as $YELLOW | "\u001b[2;31m" as $RED
  | " \($GRAY)|\($R) " as $SEP
  | (.columns // 80) as $cols
  | (.tasks // [])[]
  | select(.id != null)
  | . as $t
  # model + effort, e.g. "sonnet-5-5 high"
  | ([ ($t.model // empty | tostring | sub("^claude-"; "")),
       (if $t.effort != null then ($t.effort | tostring | ascii_downcase)
        elif $inherited != "" then "~" + ($inherited | ascii_downcase) else empty end)
     ] | join(" ")) as $me
  # tokens / window (pct%)
  | (if $t.tokenCount != null then
       ( ($t.tokenCount | human)
         + (if $t.contextWindowSize != null then "/" + ($t.contextWindowSize | human) else "" end) ) as $ctx
       | (if $t.contextWindowSize != null and $t.contextWindowSize > 0
          then ($t.tokenCount * 100 / $t.contextWindowSize | round) else null end) as $pct
       | { plain: ($ctx + (if $pct != null then " (\($pct)%)" else "" end)),
           color: ($GRAY + $ctx + $R
                   + (if $pct != null
                      then " " + (if $pct >= 90 then $RED elif $pct >= 70 then $YELLOW else $GREEN end)
                           + "(\($pct)%)" + $R
                      else "" end)) }
     else null end) as $ctxseg
  # status + elapsed
  | ( ([ ($t.status // empty),
         (if $t.startTime != null then ((($now - ($t.startTime / 1000 | floor)) | if . < 0 then 0 else . end) | elapsed) else empty end)
       ] | join(" "))) as $st
  | (if $st != "" then
       { plain: $st,
         color: ((if ($t.status == "failed" or $t.status == "killed") then $RED else $GRAY end) + $st + $R) }
     else null end) as $stseg
  | [ $ctxseg, $stseg ] | map(select(. != null)) as $rest
  | ($rest | map(.plain | length + 3) | add // 0) as $restw
  | ($t.name // $t.label // $t.description // "") as $nm
  | (($me | length) + (if $me != "" then 1 else 0 end)) as $mew
  | ([$cols - $restw - $mew, 4] | max) as $budget
  | (if ($nm | length) > $budget then $nm[: ($budget - 1)] + "…" else $nm end) as $nmt
  | ([$nmt, $me] | map(select(. != "")) | join(" ")) as $head
  | ([ (if $head != "" then $CYAN + $head + $R else empty end) ] + ($rest | map(.color)) | join($SEP)) as $line
  | {id: $t.id, content: $line}
'
