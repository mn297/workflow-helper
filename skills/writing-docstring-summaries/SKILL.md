---
name: writing-docstring-summaries
disable-model-invocation: true
description: >
  Use when writing or rewriting a module, class, or public-function docstring,
  or a comment on code you add or change. Covers summary lines that read as a
  noun pile, a label, team jargon ("adapter", "stand-in"), or a spec citation;
  comments that are bare labels or lack a unit, source, convention, or reason;
  and field notes (dates, spec sections, "per decision X", change history) in
  either. Also for "docstring style", "comment style", "verb analog cadence".
compatibility: claude-code cursor codex gemini-cli opencode
metadata:
  tags: "Docstrings, Prose, Comments, Readability"
  category: "writing"
---

# writing-docstring-summaries

The summary line is one sentence that gives a reader a picture. Not a label.
PEP 257 and the project style fix the mechanics. This skill picks the sentence.

> [verb] a [real analog] by emitting the [named payload], [cadence].
>
> `Emulate a live weather station by yielding one Reading per sample.`

Answers: what is this pretending to be, what does it emit, how often.

Priority: factual accuracy > useful information > natural prose > template
conformity. Never sacrifice a higher priority to satisfy a lower one.

## Pick the shape first

Match the shape to what the code is. Fill only the slots that exist in reality.
An invented analog or cadence is worse than a noun pile.

| The thing is... | Summary-line shape |
|---|---|
| Stands in for a real system and emits on a clock or step (replay, emulator, fake device, pump) | verb + analog + payload + cadence |
| Time-shaped, no real-world analog (renderer loop, iterator, scheduler) | verb + payload + cadence |
| One-shot transform (ingest, parser, materializer, exporter) | verb + input + named output |
| Pure functions or values (math, texture, constants) | verb the effect, or a noun phrase naming the thing + what needs it |
| Registry, seam, index, protocol module | noun phrase naming the boundary + what it defines or decides |
| Data class or state object (dataclass, NamedTuple, TypedDict) | noun phrase naming the state it carries + its owner or lifetime, unless obvious |

An analog is something a reader outside this repo already knows. If none
exists, drop the slot.

These are shapes, not sentence templates. Use whatever wording makes the
actual behavior easiest to picture.

## The slots

1. **Verb**: what the code does (`Emulate`, `Replay`, `Ray-cast`, `Yield`).
   Functions and methods use the imperative (`Emulate`, not `Emulates`).
   Modules and classes may lead with a noun phrase.
2. **Analog**: the real thing (`a live weather station`), not the internal role
   (`stand-in`, `adapter`, `source`).
3. **Payload**: the message or type names (`Reading`, `Snapshot`, `Correction`),
   not a category word (`reading-stream source`).
4. **Cadence**: the time or step shape (`one Reading per sample`, `every
   stride`). For streams and replays, cadence is often the point.

Use the project's actual type and domain names when they make the sentence
more precise. Do not replace precise technical terms with vague everyday
language merely to avoid jargon.

## Hard rules for line 1

- True first. State no role, payload, cadence, ordering, unit, or guarantee that
  the code does not support. When unsure, drop the slot. A missing fact costs
  the reader a look at the code. A false one survives review.
- One sentence on one physical line, inside the project's line length
  (`pyproject.toml` / `ruff.toml`; count indentation and opening `"""`),
  ending in a period.
- Add information beyond the identifier and signature. Reuse their terminology
  when it helps precision, but do not merely expand the identifier into a
  sentence. `def replay_log(): """Replay a log."""` adds nothing.
- No title-case label, no line that ends in a colon.
- No citation. A stable external source may close the body.
- Read as natural prose, not as a completed checklist of slots.

## The rest of the docstring

Add a body only when the summary leaves something important unsaid.

Describe whichever facts matter to the reader:

- Where the data comes from.
- What the code returns, emits, or changes.
- What this is not, when confusion is likely.
- Who consumes the output, when that explains the contract.
- Behavioral guarantees, limitations, or constraints that will bite.
- Non-obvious preconditions, side effects, or failure behavior.

Omit implementation details that are already clear from the code and do not
affect how the caller uses it. Rationale comes last, then a stable external
source (paper, standard, upstream file) if one exists.

A one-line docstring is complete when the summary is sufficient.

```python
"""Emulate a live weather station by yielding one Reading per sample.

``replay_log`` walks a recorded log directory and yields the same messages
a live station would, including a Snapshot every ``stride`` samples.
There is no sensor on this path. Values come from readings_ref.csv,
not from hardware.

``script_corrections`` wraps any source to mimic a smoother's
arrival-then-revise behavior for consumer tests: it perturbs snapshot
values at arrival and later corrects them with Correction batches.
"""
```

Preserve the project's existing conventions for parameter, return, exception,
and attribute documentation. This skill governs the prose, not the docstring
format.

## Reject these leads

| Bad | Why |
|---|---|
| `File-replay reading-stream source + scripted synthetic corrections.` | Noun pile, no verb. Reader must decode the architecture before the sentence means anything. |
| `Stand-in for a live station (spec section 4).` | Internal role instead of behavior, no payload or cadence, and a spec cite. |
| `The recorded adapter of the reading-stream contract:` | "Adapter" names an architectural role, not what the code does. Ends in a colon. |
| `Replay the log by replaying the log dir.` | Same information as the identifier. Zero added information. |
| `Efficiently and seamlessly process incoming data.` | Generic praise instead of observable behavior. |

## Already good: leave as is

These leads pass with slots missing, because those slots do not apply.

| Lead | Why it passes |
|---|---|
| `Ray-cast depth images from a triangle mesh without a simulator.` | Verb + payload. A renderer emulates nothing and has no cadence. |
| `Convert a recorded station directory into a runnable sample source.` | One-shot transform: input + output. |
| `Interfaces that determine where a run obtains its samples.` | Names the boundary and what it decides. |
| `The accumulated readings and corrections for one station session.` | Names the state and its lifetime. |
| `Scale a quaternion to unit length without changing its rotation.` | Reuses the identifier's terminology but adds a behavioral guarantee. |

Edit an existing summary only for one of these reasons:

- It is wrong or stale.
- It fails a hard rule above.
- You edit that docstring for another reason.

Resemblance to a template is not a reason.

## Comments on lines you write

A comment carries a fact the reader cannot readily get from the code.
Five kinds earn their place:

| Comment on | It carries | Example |
|---|---|---|
| A constant or configuration value | Unit first, then where the value comes from | `MAST_HEIGHT = 10.0  # m, anemometer over the ground (WMO standard exposure)` |
| A choice that looks arbitrary | The reason for the choice, with measured evidence when available | `# Polling every 60 s misses gusts and makes the daily peak read 4 m/s low.` |
| A frame, sign, shape, or index order | The convention the next line depends on | `# Wind direction names where the wind comes from, so the plotted vector takes the opposite sign.` |
| An ordering constraint | What must come first, and why | `# Limit BLAS threads before numpy loads; thread overhead dominates these small matrix solves.` |
| A domain invariant or design constraint | The requirement that makes the implementation necessary | `# Missing observations must remain distinct from measured zeroes.` |

- Write a block comment as full sentences: a capital letter, a verb, a period.
  A label (`# armature`, `# per-kind worst`) is not a comment. Write the
  sentence it stands for, or delete it.
- A trailing comment on a value can be a unit and a phrase (`# m, bump top`,
  `# (N, 4) xyzw`).
- Name units, frames, and sources exactly: `rad`, `T_W_imu`,
  `WMO-No. 8 (wind chapter)`.
- A measured number beats an adjective: "reads 4 m/s low", not "reads low".
- Measurements are not mandatory when the reason follows from a domain
  requirement, mathematical property, or correctness constraint.
- State only units, frames, causes, requirements, and measurements supported
  by the code, a reliable source, or an actual run. Do not invent a reason
  merely because a choice looks arbitrary.
- Do not narrate the next line of code. Explain what the reader needs to
  know to understand why that line is correct.
- When the code already says it, write no comment.

These categories describe useful information, not an exhaustive taxonomy.
A comment earns its place when removing it would cost the reader a meaningful
fact or require them to reconstruct a non-obvious reason.

## Describe the code, not its history

Docstrings and comments describe the code as it is now. A reader next year has
the code, not your spec, your plan, or this session. Field notes go in the
commit message or the PR:

- Dates and phase or task names (`2024-03-07`, `Phase 2`, `Task 3`).
- Pointers to a temporary spec, plan, or review (`spec section 4`,
  `see plan.md`, `per review`).
- Decision and ticket ids (`per decision D3`, `JIRA-412`, `as agreed`).
- Change history (`now uses`, `was 60`, `changed to`, `no longer`, `fixed:`).

Write the reason itself, not where it was decided:

| Field note | Present fact |
|---|---|
| `# Per decision D3 (2024-03-06), use float64.` | `# float64 preserves finer timestamp resolution as elapsed time increases.` |
| `"""Replay a log dir (spec section 4, Phase 2)."""` | `"""Replay a recorded log directory as live Reading messages, one per sample."""` |
| `# Changed missing readings to NaN after review.` | `# NaN distinguishes missing readings from measured zeroes.` |
| `# Fix for the thread issue in Task 3.` | `# Set the thread limit before importing numpy.` |

The rewritten fact must be supported by the implementation. Do not replace
a historical reference with a speculative explanation.

Name a source when the reader can locate a specific, durable reference:
a paper, standard, datasheet, protocol specification, or pinned upstream
file. Cite it for the fact it establishes, not for permission to make a
design choice.

A measured number stays when it remains relevant. The date of the measurement
goes unless the date is itself part of the technical meaning.

Dates, versions, and identifiers that are part of the domain, a compatibility
boundary, or an externally defined contract are facts, not field notes.

## Scope

- **Summary-line rules:** module, class, and public-function or method
  docstrings, and leading comments that describe what a file does.
- **Comment rules:** all comments you add or change, including comments in
  tests and private helpers.
- **Field-note rules:** every docstring and comment you write, including
  private-helper docstrings and test documentation.
- **Not covered:** commit messages, PR descriptions, chat, and development
  notes intended to record history.

Touch only what is in scope. Leave unrelated existing docstrings and comments
in the same file as they are, including ones that fail the rules above.

Do not add documentation solely to demonstrate compliance with this skill.
Do not refactor code to make its documentation fit a preferred sentence shape.

## Self-check

Before you leave a docstring or comment:

1. Every slot you filled exists in the code: no invented analog, no cadence
   on a thing without a clock or step, no unsupported payload or guarantee.
2. A reader who does not know this repo can picture the subject from line 1.
3. Line 1 passes every applicable hard rule and reads as natural prose.
4. The body adds information the summary does not already carry.
5. Each comment carries a meaningful fact, convention, constraint, or reason
   that the code alone does not readily communicate.
6. Nothing you wrote records development history, a temporary plan,
   a review decision, or an unsupported explanation.
7. You changed nothing out of scope and no summary outside the edit reasons.
8. Removing any sentence would cost the reader information. If not, remove it.
```