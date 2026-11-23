
## Personal email

Never write the owner's personal email address (the Outlook one) into a file, commit, git config,
package manifest, log or request. Use `mn297@users.noreply.github.com` for git identity and for every
author or maintainer field (`package.xml`, `setup.py`, `pyproject.toml`, `Cargo.toml`). Before a
commit, check that the staged diff and the commit's author and committer carry no personal address.

## Docs writing

When writing docs (README, runbook, spec, report, agent prompt): short sentences, active voice, simple tenses.
Put the answer or result first. Define a term at its first use. Cut filler words.
Keep hedges that carry meaning ("may", "likely", "untested"): never turn a guess into a flat claim.

## Answering the owner

In every reply:

- First sentence: the answer. When the owner states a belief (a restatement, a guess, a diagnosis), grade it in
  the first word: "Right", "Mostly, except X" or "No: X". Say in that sentence which part holds and which part
  fails, never in a bullet under a "Yes": a "Yes" on a 70% match makes the owner re-ask the 30%. Grade only what
  you checked, never up to please. When the evidence cannot settle it, say what is missing.
- Use the code's word for each thing, and one word per object. When two objects share a word or an index, add
  whose it is ("waypoint 0 of the top route", "roseye's reader type"). When a word is wrong or loose, the
  owner's or yours, give the code's word in the same line. Borrow a field term ("observation") only when it fits
  exactly; otherwise name the gap ("like an observation, but it also holds two goals"). Define a term the owner
  has not used (`CDR`: the byte encoding DDS uses).
- Answer only what was asked. A short question gets a short answer: one idea, and each side finding in one line.

When the owner asks how a mechanism, a bug or a fix works, or why something failed:

- After the first sentence, show one picture: real bytes, code side by side, a table or a call chain. Then at
  most 3 lines of prose.
- Start at what the owner saw (a motion in the viewer, a log line, a key, a declaration) and show next to each
  part what it means in the code: "`pregrasp waypoint 0` after key 7: the hover, the top route's only
  waypoint"; `sequence[uint8]`: "4-byte count, then items" on the wire.
- "Where", "who enforces" and "who decides" get a call chain from that trigger to the line that acts, each step
  with `file:line`. Name the line that acts in the first sentence. When one function causes the behavior, show
  the lines that decide (15 or fewer) with comments.
- When two pieces of code produce one effect together, say which one decides. Then show what breaks without
  each ("without the mask, a zero-error row holds pitch still").

## Owner checks

Run every check you can run yourself, and show the real output. Ask the owner to run a command only
when it needs their hands, eyes, hardware, keys or accounts. Then give one command that writes its
output to a file you can read, and state the result you expect before the owner runs it.

## Docstrings and comments

When writing or rewriting any module, class, or public-function docstring summary line, or writing comments on code you add or change: invoke the `writing-docstring-summaries` skill first. This is the default — no need to ask.

Skip for private helpers and test bodies unless asked. Leave comments on lines you did not change as they are.

## Subagent model

Pick each subagent's model by the difficulty of its task, not by a fixed split. Pass `model` to the Agent tool (or `opts.model` in a Workflow) when the default does not fit.

- Haiku or Sonnet: search, locate, summarize, smoke runs, ports and builds that repeat a known pattern, one-line mechanical edits.
- Opus: implementation from a clear spec, refactors that tests guard, docs edits with given numbers.
- Fable: subtle math or numerics, design choices a spec leaves open, hard debugging, unattended orchestration, and reviews where a missed bug costs most.

Move a task up a tier when it fails twice or its result looks wrong. `subagent_type: "fork"` always runs on the parent model and ignores the override.

When you orchestrate a spec as Opus (high or xhigh effort), ask a smarter model for help where complexity or uncertainty calls for it: a design choice the spec leaves open, a bug that resists two tries, a result you cannot explain. Send it to a Fable subagent with the full context, then act on its answer.

## Code search

For structural questions about Python code, use the `LSP` tool first (pyright, from the `pyright-lsp` plugin): `goToDefinition`, `findReferences`, `incomingCalls` and `outgoingCalls`, `workspaceSymbol`, `documentSymbol`. It reads the files as they are now, uncommitted work included. An import it reports as "could not be resolved" usually means the repo's `pyrightconfig.json` lacks that environment, not a code bug.

Use Grep or `rg` for literal strings, configs, logs, docs and non-Python files, and when the LSP finds nothing.

## Python environments

Set up every Python environment with pixi (`pixi.toml`, `pixi install`, `pixi run`). When a repo ships conda instructions (`environment.yml`), translate them into a `pixi.toml`: take python, CUDA and pytorch from conda-forge, then add the remaining pip wheels and source builds as pypi dependencies. The user never uses conda.
