---
name: mn-code-map
disable-model-invocation: true
description: >
  Make a code map of a research codebase: one HTML page a new reader uses to
  learn how the code fits together, from the command to the outputs, with a
  flow diagram, one lane per experiment or entry point, the config presets,
  the invariants and where they break, real numbers from runs, and the gaps
  against the target shape. Also the markdown file inventory before a
  refactor. Use it whenever the user asks for a code map, a map of the code,
  an architecture page or ARCHITECTURE.md, an onboarding page, "how does this
  codebase fit together", "I want to read and understand this code", or a
  before/after map of a refactor, even if they do not say "code map". Not for
  explaining one function or concept in chat (mn-explaining-new-topics) or a
  single caller/callee lookup (the `LSP` tool).
compatibility: claude-code
metadata:
  tags: "Docs, Architecture, Code map, Onboarding, Refactor"
  category: "documentation"
---

# mn-code-map

A code map is a map of a country, not an atlas of its states (matklad). It
tells a new reader where things are and how data moves between them, so that
they can open the right file on the first try. It does not explain each
function. The first one was `experiments/mission-2-newton-trees/docs/code-map/index.html`
in `~/tree_perception`. Read it before you write a new one: it is the model
for tone, density and layout.

Two products exist. Make the one the user asked for, or both around a refactor.

| Product | When | Where |
|---|---|---|
| File inventory (markdown) | Before a refactor, or for a big repo nobody has mapped | `docs/research/<date>-<project>-code-map.md` at the repo root |
| Code map page (HTML) | The reader wants to understand the code as it is now | `<project>/docs/code-map/index.html` |

The page layout, the landing card and publishing come from
`mn-organizing-project-docs`, and the page contract from `artifact-design`.
Prose: short sentences, active voice, answer first. Load those skills when you
reach the writing step, not before.

## Why the page looks the way it does

The owner reads by tracing one concrete example end to end, in the order the
data flows, with real numbers at each step. Decorative "anatomy" figures and
class diagrams did not help and were deleted. So the page has one flow
diagram, a section per stage, and numbers that come from real run folders.
A claim the reader cannot check is worse than a missing claim: every path,
symbol and number on the page must resolve, and a script checks that.

## Steps

### 1. Pin the commit

Run `git rev-parse --short HEAD` and `git status --porcelain` in the project.
The page states the commit it describes, in a
`<meta name="code-map-commit" content="<hash>">` tag and in one visible line
under the title. If the tree is dirty, say so on that line. Later,
`verify_page.py --stale` lists the cited files that changed since that commit.

### 2. Build the inventory with the script

```bash
python3 ~/.claude/skills/mn-code-map/scripts/inventory.py <project-dir> > <scratchpad>/inventory.md
```

It lists every tracked source file with its line count, how many other files
import it, its first docstring line and its top-level names, and it marks
entry points (a `__main__` guard, a `__main__.py`, or a file nothing
imports). Read the output, do not paste it. Files with many importers are the
spine of the code. Entry points are where the lanes start. Use the `LSP`
tool for callers and call chains. For the
markdown inventory product, keep the script's table and add one plain
sentence per file on what it is for.

Around a refactor, write the inventory before the first edit, and after the
refactor add a table that maps each old name to its new name. The dated
specs and prompts keep the old names, and that table translates them.

### 3. Trace one real run end to end

Pick the cheapest entry point that exercises the whole path (a run of a few
seconds). Run it if it is cheap, at low priority, and read the code in the
order the data flows: command, config, the code that produces data, the log
or file it writes, the code that estimates or trains, the evaluator, the
output folder. Write down each hop as `file:symbol`. This trace becomes the
flow diagram. Name the stages with the project's own words. A sim-to-real
project usually has producer, episode log, estimator, evaluator and outputs.

### 4. Write the page

Use these sections in this order. `references/sections.md` gives what goes
into each one, with examples from the ntree page. Skip a section only if the
project has nothing for it, and say so in one line.

1. Title, one-paragraph summary, the commit line, and how to run the cheapest example (a copy-paste block).
2. One flow from the command to the outputs: one diagram (inline SVG or plain boxes and arrows) and a table of its arrows (from, to, what moves, `file:symbol`).
3. Where is the thing that does X: 8 to 15 rows that each name a task a reader will have ("where is the loss defined", "what writes the run folder") and the `file:symbol` that does it.
4. One lane per experiment or entry point: the file at each stage of the flow, like Chromium's "Life of a URL Request".
5. The conditions of every preset or config: the fields that differ from the defaults, and the measured cost of one run.
6. Invariants and where they break: the rules the design depends on, often stated as an absence ("the estimator never reads ground truth"), and each place in the code where a rule is broken, with `file:line`.
7. Numbers from the runs: each number with the run folder or file it came from.
8. Gaps against the target shape: where the code still differs from the design the owner wants.
9. Files read: the files this page was built from, at the pinned commit.

Keep each section to about ten concepts. If a section needs more, the
project needs two pages, not a longer section. Name files and symbols in
`<code>`, but do not link every one: links rot, names can be searched.

### 5. Check every claim with the script

```bash
python3 ~/.claude/skills/mn-code-map/scripts/verify_page.py <page> --root <repo-root>
```

It finds every path, `path:line` and code symbol on the page, and reports the
ones that do not resolve: a missing file, a line past the end of the file, or
a symbol that no source file mentions. Fix each one, or mark it unverified on
the page. Its NO SYMBOL list is only a warning: a cited line that holds none
of the symbols of its table row and sits inside no function of those names.
Look at each one. On the ntree page, 29 of 195 line refs were flagged and all
were correct, because one row cited several lines for different reasons. Put
each `file:line` right after the symbol it names, as in `held_bend`
(`statics.py:103`), and the warnings fall. A pre-refactor inventory fails this
check by design: its files are gone.
Then check the numbers by hand: open the run file each number cites and make
sure that the value is the same. Run it again with `--stale` before you
publish an update to an old page.

### 6. Test the page on a fresh reader

Write 6 to 8 questions a newcomer will have, and find the answers in the code
yourself first (file and symbol). Good questions follow the data: "Which
function computes the loss?", "Which file writes metrics.json?", "Can the
estimator read the true values, and where does truth still leak in?". Then
start a fresh subagent that gets only the page path and the questions, with
no access to the code. Grade each answer as right or wrong against your
answers. For each wrong answer, fix the page where the reader went wrong,
not the question. Report the score to the user (for example 7 of 8).

### 7. Publish and report

Follow `mn-organizing-project-docs`: add the landing card, link the page from
the project README, serve `docs/` and fetch every internal link. Tell the
user the commit the page describes, the newcomer score, and any claim marked
unverified.

## What to avoid

- A class diagram or a per-function diagram. One flow diagram carries the page (C4: code-level diagrams only for the most complex part).
- Numbers from memory or from an old report. Every number cites its run file.
- A summary of what each file does in prose paragraphs. That is the inventory's job, as a table.
- Invented structure. If the code does not have a clean stage boundary, the gaps section says so. The flow diagram shows the code as it is.

## Sources

`references/sources.md` lists the practice this skill draws on, with links:
matklad's ARCHITECTURE.md, Chromium's "Life of a URL Request", C4, arc42,
CodeTour, Aider's repo map, DocAgent and CodeWikiBench.
