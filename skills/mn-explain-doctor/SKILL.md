---
name: mn-explain-doctor
disable-model-invocation: true
description: Review this conversation (the recent part or all of it) for places where an explanation did not land, find what finally made it land, and turn that into style rules the owner can codify. Use when the owner says "explain doctor", "why did that take so long to understand", "what explanation style works for me", "optimize how you explain", "match my brain", "review how you explained X", or asks after a long back-and-forth what should change next time. Not for judging the owner's engineering habits (mn-roast-me) and not for a code review.
---

# mn-explain-doctor

Find where an explanation cost the owner extra turns, name the cause, and give the rules that would have
saved those turns. The output is short: a diagnosis the owner can read in one minute, and rules to keep.

## Scope

- Default: the explanation thread the owner names, or the last topic with 3 or more follow-up questions.
- "whole history": every thread in this conversation; group the findings by cause, not by time.
- Read the conversation and this project's feedback memories. An earlier session may have taught the word or
  the index the owner now uses. Read code, logs or run output only to check a claim (step 2).

## Method

1. **List the thread.** One line per owner turn on the topic: their words (quoted, short), the owner's model
   (what they believe at that turn), then what the owner was missing. Mark each turn as one of:
   - `claim`: the owner states a diagnosis or a guess of their own (`the sequence is too restrictive`);
   - `re-ask`: the owner asks the same thing again in other words;
   - `term`: the owner asks what a word means (`CDR?`);
   - `restate`: the owner says it back in their own words (`so we just dont gate first`);
   - `misread`: the restatement is wrong (`so its not cdr then`);
   - `artifact`: the owner asks for a concrete thing (`show code side by side`, `byte compare`, `call chain`);
   - `landed`: the next owner turn builds on the answer. With no next turn on the topic, write `unknown`.
2. **Check each claim and restatement** against the code, the log or a run before you call it wrong. Grade it:
   right, mostly (name the exception), or wrong. If the evidence cannot settle it, write `unknown`. Then check
   the answer's own claims the same way: an answer that graded the owner wrongly is a cause in step 3.
3. **Find the cause of each extra turn.** Pick from this list, or name a new one:
   - **Prose before picture.** The answer described a mechanism that a table, bytes, a diff or code would show.
   - **One word, two things.** A word or an index was used for two objects (`layout` for the publisher's type
     and the reader's type; `waypoint 0` of two routes), so the owner could not tell which was meant.
   - **Undefined term.** An acronym or a name of a project or format appeared with no definition (`CDR`).
   - **Hidden rule.** The answer relied on a rule the reader cannot see in what was shown (`sequence` means
     "4-byte count, then items").
   - **No path.** The owner asked "where does it happen" and got a summary in place of `file:line` steps.
   - **Too much at once.** Several ideas in one answer, so the owner picked one and asked again.
   - **Framing that misleads.** A phrase invited a wrong inference (`wrong layout` read as `not CDR`).
   - **Model left standing.** The owner's claim held in part, and the answer denied it flatly or ignored it,
     without naming the part that holds and the part that fails.
   - **Taught earlier.** An earlier answer or memory taught the reading the owner now uses (`the high pose is
     Waypoint 0`, with no route named).
   - **Bad source.** The log line, name or comment the owner read is ambiguous by itself (`pregrasp waypoint 0`
     names no family).
4. **Find what landed.** Quote the answer that the next owner turn builds on, and say which form it had: bytes
   table, side-by-side code, one-line definition, call chain, a graded restatement. With no such turn, write
   `unknown`.
5. **Write the ideal first answer.** Rewrite the first answer of the thread so it would have landed in one or
   two turns. Keep it under about 25 lines, and no longer than the original. It is the proof that the rules
   work.
6. **Write the rules.** Up to 5 rules. First name each CLAUDE.md line that was broken: a broken line needs no
   new rule. A new rule needs two turns as evidence, or one turn plus the owner's own request. Prefer three
   words added to an existing line over a new line. Each rule: one imperative sentence, the evidence, and when
   it applies.
7. **Say where to codify each rule.** One of:
   - the global `~/.claude/CLAUDE.md` (applies to every project and every answer);
   - a skill (applies to one kind of task, for example explaining a mechanism or a bug);
   - the code: a log message, a name or a comment, when the source itself misleads (a "Bad source" cause);
   - a memory of type `feedback` (per project: use it for facts about this repo, not for style rules);
   - nowhere (a one-off).
   Recommend one place per rule, with a one-line reason. Do not write the file unless the owner says so.

## Output

```
## Thread: <topic>, <N> owner turns, <M> extra
| # | Owner said | Owner's model | Kind | Graded | Missing |
...
## Causes
- <cause>: turns #a, #b. <one line>
## What landed
- <quote, short>: <form>, or unknown
## Ideal first answer
<the rewrite>
## Broken CLAUDE.md lines
- <line>: turn #a
## Rules to keep
1. <rule>. Evidence: #a, #b. Codify in: <place>, because <reason>.
```

Keep the whole output under about 60 lines. No praise, no apology, no summary paragraph at the end.
