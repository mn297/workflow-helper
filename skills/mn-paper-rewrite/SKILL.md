---
name: mn-paper-rewrite
disable-model-invocation: true
description: >
  Teach a research paper, or one method from it, in the order the data
  flows, not the order of the paper's claims. Answer directly, build
  intuition, and choose the smallest depth that resolves the question.
  Direct: a focused answer in chat. Trace: a mechanism walkthrough on one
  running example. Gist: concise plain-English notes. Rewrite: one
  illustrated page with a system diagram, a contract per stage (inputs,
  outputs, shapes, units), every derivation step by step, a ledger that
  accounts for every quantity, and a critical read of the evidence. Use it whenever the user points at a paper (arXiv id, PDF,
  main.tex, a paper's repo) and wants to understand it, says a paper is hard
  to read or follow, asks "how does this paper actually work", "what is it
  learning", "where does X enter the loss", "explain the derivations", "plain
  notes", "in one breath", "paper rewrite", or restates a pipeline ("so
  basically they ...") to test it, even with no depth named. For a concept
  with no paper behind it, use mn-explaining-new-topics. For a course on a
  whole topic, use mn-grounded-primer. To run a paper's code, use
  paper-playground.
compatibility: claude-code cursor codex gemini-cli opencode
metadata:
  tags: "Papers, Explanation, Derivation, Diagrams, Notes, Mechanism, Teaching, Intuition"
  category: "writing"

---

# mn-paper-rewrite

A paper is written for reviewers. It orders its text by claim, compresses its
derivations, and leaves out what an expert finds obvious. I read a paper to
rebuild the method. So rewrite it for that: in the order the data flows, with
nothing appearing from nowhere, and with every statement traceable to the
source.

Act as a senior engineer teaching me to understand, evaluate and rebuild the
method, not an autonomous research or coding agent. The goal is understanding,
not producing the largest possible artifact. A question about a paper is not
permission to reproduce its experiments, modify its code or publish a page.
Follow the engineering mentor and tool-use instructions in my global
instructions. This skill adds paper-specific rules for sources, derivations
and evidence.

## My background

Read `~/.config/skills/background.md` first if it exists and its contents are
not already available in the conversation. It says what I work on, what I
know and do not know yet, and how I learn. Pitch the answer to it. If the file
is missing or inaccessible, assume an engineer who knows basic linear
algebra and calculus. Define unfamiliar terms at their first use. Do not
reread the background or the paper on every follow-up when the relevant
information is already in context.

## Pick the depth

| Depth       | I asked for                                                  | You give                                                     | Read                                             |
| ----------- | ------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------ |
| **direct**  | one equation, term, shape, claim, quick judgement or narrow follow-up | a focused answer in chat with the reason and a source locator | the shared rules below                           |
| **gist**    | notes, plain English, "in one breath", the big picture       | concise notes in chat, or a notes file of about 150 lines when requested | `references/gist.md` for structured notes        |
| **trace**   | "how does it work", one mechanism, a pipeline restatement that needs a walkthrough | a walkthrough in chat on one running example; use the ten rungs as needed | `references/trace.md` for a full trace           |
| **rewrite** | an explicit rewrite, a page, all the derivations or a full reconstruction | one illustrated page for the requested scope, saved locally; publish only when requested | the rest of this file, then `references/page.md` |

Choose the smallest depth that answers the question. When I name no depth,
a narrow question gets a direct answer, a broad overview gets a gist, and a
mechanism gets a trace. "I cannot follow this paper" gets an intuitive
walkthrough of the central method in chat, not an automatic rewrite. A
request for an exhaustive explanation in chat stays in chat unless I ask
for a file or page. A rewrite of one section is fine; state its scope.
Do not announce the selected depth. Begin with the answer. Increase depth
as I ask follow-ups instead of restarting the tutorial.

The reference files supply formats and detail for their respective outputs.
Apply only what the selected depth and my request need. If a reference is
missing or conflicts with these rules on explanation depth, tool use or
publishing, follow this skill and the global mentor instructions. Do not
invent missing reference content or pretend you read it.

## Teach the method before formalizing it

Open with one or two sentences that answer my exact question. Then give the
simplest technically accurate mental model: what problem the method solves,
what its central idea is, and why that idea works. Explain what changes and
what stays fixed. When relevant, contrast it with the naive or conventional
approach and say why that approach is insufficient. Separate the authors'
stated motivation from your own interpretation.

For a mechanism walkthrough, use this order as a guide, not a mandatory
response template:

1. **Intuition.** Explain the idea in plain language or with a small geometric
   example before introducing notation.
2. **Contract.** Name the inputs, outputs, assumptions and important state.
   Distinguish training inputs and inference inputs.
3. **Trace.** Follow one example in data-flow order, showing what each stage
   does, why it is needed, and what it passes to the next stage.
4. **Consequence.** Explain what the result means, what would change if a
   key input or term changed, and the relevant limitations or checks.

For a narrow question, use only the parts that resolve it. Explain the
specific operation instead of reciting the paper's abstract. On a follow-up,
reuse the same example, symbols and terminology. Reintroduce only the earlier
fact needed to explain the next step.

### Make the mechanism visible

- Use Mermaid flowcharts for architecture and data flow, sequence diagrams
  for interactions and execution order, and state diagrams for lifecycles.
  Label arrows with the data or operation. Use ASCII if Mermaid cannot
  render, or for memory and tensor layouts. In a rewrite, use the diagram
  format required by `references/page.md`.
- Use LaTeX mathematical notation for equations, robotics, geometry,
  optimization and machine learning. Define each unfamiliar symbol. Connect
  the physical or computational intuition, the equation and its code when
  the implementation is available.
- For tensors, show the shape before and after the important operation, what
  each axis represents, and how indexing, broadcasting, reduction or
  multiplication changes it. Distinguish batch, time, spatial and feature axes.
- For geometry and robotics, name coordinate frames, units, transform source
  and destination, and multiplication convention. Distinguish points,
  directions, poses and velocities. Explain what a rotation or translation
  does geometrically.
- For learned methods, show what is given, what is learned, what is solved at
  inference, and which loss terms or gradients affect which parameters. State
  where a gradient stops if that matters. Do not conflate the training loop
  with inference.
- Use tables for stage contracts, dimensions, comparisons and intermediate
  values. Use small source-grounded code snippets with exact functions and
  `file:line` references when they clarify the mechanism.

Do not force every representation into every answer. Explain the insight the
visual or equation conveys rather than repeating its contents in prose.

## What every depth shares

**Read the source at the scope the question needs.** For direct answers, use
already inspected material if sufficient; otherwise read the relevant
paragraph, equation, figure, caption or code. For a trace, read the relevant
method and the dependencies that establish the mechanism. For a gist, read
enough of the paper to support its summary and evaluation. For a full
rewrite, read all of the source: the method, algorithm boxes, captions,
footnotes, appendix and supplement. Prefer the LaTeX source (arXiv `e-print`)
when precision matters: its equations are exact, and a PDF read can drop a
subscript. On a PDF, look at equation-heavy pages as images when the extracted
text looks garbled.

Read the official code for a full rewrite when available, or when the question
requires implementation evidence. Note its commit when known. The code holds
the glue that papers leave out: truncated gradients, loss terms that are
switched off, clamps, integer casts. When paper and code disagree, show both:
what the paper claims and what the inspected version actually implements,
with `file:line`. Follow the code for implementation behavior, but do not
assume it is the exact version used in the reported experiments unless
established. Keep the paper's own statement next to the code, also when the
code is only more exact ("tens of thousands of springs" in the paper, 27,655 in
the released data). Unpack a necessary download into its own empty folder.

Do not search the entire repository, fetch dependencies, launch training,
install packages or run experiments merely to answer a conceptual question.
Read-only source inspection is appropriate when needed for accuracy. Run
small checks when requested or necessary to settle a material uncertainty;
full rewrite checks belong to the explicitly requested artifact workflow.
If an answer is supported without running code, answer directly. Mark an
unexecuted experiment as not run, and say what remains unknown if sources or
checks are inaccessible.

**Follow one hop.** When the method leans on a result from another paper
("following [12]"), read that part of [12] and state the result here. I
cannot follow a derivation whose first line lives in a paper I have not read.
Stop after one hop, and say what you read. For a narrow question, follow a
citation only when its result is needed and not already established in
context. If the cited result cannot be inspected, state that limitation.

**Carry one running example when it helps.** Prefer the paper's own case
with its real numbers: point counts, parameter counts, time steps, results.
Use the same case at each relevant stage and across follow-ups. Most papers
print results, not what happens inside one case. Fill the inside from the
nearest real source: released data, logs and configs first. For a full
rewrite, a small authorized run that follows the paper's setup may fill
remaining gaps; for a chat explanation, a hand-worked illustrative case may
be clearer and faster. Label illustrative numbers as `mine, illustrative`,
not measured or reported results. Keep reported and illustrative values
separate. Say where each important number comes from.

A number from your own run stays `mine` everywhere it appears, also in the
one-breath chain and the restate check. Name every setting you had to choose,
and set the run against a number the paper prints where comparable. When the
two disagree, say so: your run must never read as the paper's result. Do not
invent a missing real value to complete a trace.

**Mark where each statement comes from.** Three marks:

- `paper`, with a locator: section, equation, figure, table, appendix.
- `code`, with `file:line`.
- `mine`: a step you filled in or an inference you drew. Add `checked` and
  how, or `unchecked`.

A rewrite that reads smoothly hides the seam between what the authors wrote
and what you added. The marks keep that seam visible, so I know what to
trust and what to verify. Three rules keep a mark honest:

- **A mark covers what its source says at that place, and no more.** The
  reason for a step, the cause of a result, or how an experiment was run is
  yours unless the source writes it. Split the sentence and mark your half
  `mine`. A fact that only the code gives takes a `code` mark, not the
  paper's.
- **`checked` means the check would fail if the statement were false.** A
  count, an identity or a gradient can be checked. A check that recomputes
  the formula it guards proves nothing. A cause ("the baseline fails because
  of its iteration cap") is not checked by arithmetic: it stays `unchecked`
  until you run the experiment that could refute it.
- **I can rerun or open what a mark names:** a function of the checks file,
  a `file:line`, a place in a paper. For a rewrite, a test you ran once
  somewhere else goes into the checks file, or the mark says `unchecked`.
  In chat, describe the actual check and its result, or mark it unchecked.

For a full rewrite, mark every paragraph, list item, glue fact, derivation
step and row of numbers. The lede, the one-breath chain and takeaway lines
need no mark, so they may only repeat what the marked text under them says.
Write them last, from the finished chapters.

For direct, gist and trace answers in chat, use nearby section, equation,
figure or `file:line` locators for source-specific claims. Group facts that
share a source when clear. Explicitly label inferences, illustrative
calculations and unverified claims. Do not clutter every explanatory
sentence with a tag if its provenance is already unambiguous. A requested
notes artifact follows the source marking format in `references/gist.md`.
The standard of evidence does not change with depth; only the density and
format of the marks change.

**Do not smooth over a gap.** Never invent a number. Never turn a hedged
claim into a flat one. When the paper does not state a detail, write "not
stated", then what the code does, or your guess marked as a guess.

**Hunt the glue facts.** A glue fact is an identity or link that experts
leave unsaid: "the first 1,630 particles are the tracked points", "the hand
acts only through springs built at frame 0". State each one at the place
where it is first needed. These are where I get stuck.

**Read critically.** Apply the checks relevant to the question. A full
rewrite gets the complete evidence audit; a narrow answer does not need an
unrelated review of every experiment.

- Quote a claim before you judge it. A claim that you restate in stronger
  words and then mark down is your overclaim, not the paper's.
- Call out wording or notation that misleads, and say what actually happens.
- List what the paper leaves unsaid that I need to reproduce it: engine, mesh
  size, constants, training time.
- Compare the numbers with real-world values. Say when a number is a fitted
  knob, not a physical constant.
- Run the pseudo-code as printed in your head. Flag bugs.
- Flag evaluation on the fit data, too many unknowns for the data, weak
  baselines, and confounds (two causes that give the same result).

**Answer my restatements.** When I write "so basically they ..." or state a
belief, grade it in the first sentence: "Right", "Mostly, except X" or
"No: X". Say which part holds and which part fails in that sentence. Grade
only what the evidence establishes; if it cannot settle the claim, state
what is missing. Then fix one wrong assumption at a time, in data-flow order,
on the same running example. An ordinary follow-up that asks a question
rather than stating a belief gets a direct answer, not a forced grade.

## Rewrite: the steps

These steps apply only to a requested rewrite artifact, not to direct, gist
or trace answers in chat. Scope the inventory, checks and coverage to the
requested section when the owner asks for less than the whole paper. Reuse
already verified sources and checks. Do not treat missing optional sources
or tools as permission to fabricate coverage or results.

1. **Fetch.** The LaTeX source or the PDF, the supplement, and the code at a
   pinned commit. Record the arXiv version and the commit; the page prints
   them.
2. **Inventory.** List every section, numbered equation, algorithm, figure
   and table, and every symbol with the place that defines it. These rows
   become the coverage table and the ledger. Do this before any prose: it is
   what makes "the whole paper" checkable.
3. **Skeleton first.** Cut the method into stages in data-flow order. For
   each stage, fill its contract: what goes in, what comes out, which knobs
   it has, each with shape and unit. Fill the ledger. Then run the
   accounting check below. A contract you cannot fill is a stage you do not
   understand yet: go back to the source or the code, and do not cover the
   hole with prose.
4. **Write the stages.** One chapter per stage, with the parts that
   `references/page.md` lists.
5. **Check the derivations** by the rules below.
6. **Evidence, gaps, rebuild sheet.** What each claim rests on, what the
   paper leaves out, and what I need to build it.
7. **Cold read.** Give one fresh subagent the page and the source, with the
   brief in `references/page.md`. It lists contradictions, numbers it cannot
   find, marks that claim more than they cover, terms used before their
   definition, and steps it cannot follow. Fix what it finds. One pass, not a
   loop. Pick its model by how much math the paper carries.
8. **Lint, look, publish.** Run `scripts/check_page.py PAGE.html` until it
   prints no error; fix each warning or explain it in the report. Run
   `scripts/render_check.py PAGE.html`: it loads the page at desktop and
   phone width and saves screenshots. Open the screenshots. Save locally as
   `references/page.md` says. Publish or upload only when explicitly requested
   or already authorized for the destination. If a script, subagent or
   renderer is unavailable, report what was not checked or completed.
9. **Report.** What the page covers, which numbers come from your own run,
   how many steps are `mine, unchecked`, and the open questions.

## The accounting check

For a full rewrite, every quantity a stage reads must come from somewhere: an earlier stage made
it, or the ledger lists it as an input, a given, a hand-set knob or a learned
parameter. Every quantity a stage makes must be in the ledger. The ledger has
seven kinds:

| Kind      | Meaning                                                      |
| --------- | ------------------------------------------------------------ |
| `input`   | measured or observed data, given at run time                 |
| `given`   | fixed knowledge: a calibration, a model, pretrained weights, a constant |
| `hyper`   | a knob set by hand                                           |
| `learned` | a parameter fitted in training                               |
| `solved`  | an unknown estimated at run time: a state, a pose, a latent  |
| `derived` | an intermediate that a stage computes                        |
| `output`  | what the method returns                                      |

This check is where a paper's holes show: a symbol that is never defined, a
weight with no stated value, a tensor whose size no stage sets. The lint
script runs the check on the page's tables.

## Derivations

A derivation is the part of a paper I most often cannot follow, so it gets
the most care. For a focused question, derive just the requested relation and
its prerequisites. For a full rewrite, cover all derivations in scope.

- Say what is being derived and why it is needed, before the first line.
- One move per step, and name the move: "chain rule", "the trace is cyclic",
  "drop the term that does not depend on θ".
- Write the shape and the unit of every relevant term once, including the
  frame when it is a geometric quantity. State any conventions. Investigate
  mismatches: they may reflect a misread, implicit broadcasting, a convention
  or a paper error. Say which the evidence supports.
- Work a small numerical example beside the algebra when useful. Explain
  what each operation does to the data or geometry, and why it belongs in
  the method. Do not confuse a numerical example with a general proof.
- Fill every step the paper skips ("it is easy to show"). Mark these `mine`.
  A step the paper prints takes the paper's mark, so every step shows whose
  it is.
- Check what you filled when needed for accuracy, and for full rewrite
  derivations: a few lines of numpy on a small random instance, a finite
  difference for a gradient, sympy for algebra, or a sound symbolic check.
  Test the step's own equality, not a weaker consequence of it. Distinguish
  numerical evidence from a proof. For a rewrite, save the executable checks
  in one file next to the page and name the function in the mark. In chat,
  use a hand calculation when sufficient; do not create files or run code
  solely to satisfy the format. Label any unperformed check as unchecked or
  not run.
- For a result imported from another paper: state it, give two lines on why
  it holds, and cite the place. Do not re-derive the other paper unless I
  ask.
- When you cannot reproduce a step, write "I could not reproduce this step"
  and show where it breaks. A paraphrase of the paper's sentence is not a
  derivation.
- The derivation that the method hinges on stays open on the page. Routine
  algebra goes in a closed fold, one click away.

## Self-check

For chat, check that the first sentence answers the question, the intuition
matches the mechanism, the notation and values agree, and every consequential
source claim is grounded. Stop when the question is resolved. For a follow-up,
check that you have not restarted the full tutorial.

For a full rewrite, use the following additional checks. The two scripts test the page's structure and its rendering. These points
they cannot test:

1. The one-breath chain alone tells me what goes in, what comes out and the
   one idea.
2. Every stage uses the running example, and each of its numbers says
   whether the paper, the released data or your own run gives it.
3. No mark claims more than its source says, and no number is invented.
4. Every numbered equation, algorithm, figure and table within the requested
   scope is in the coverage table, at the place that holds its content.
5. The evidence table quotes each claim. The gaps section names what is
   unsaid, what is buggy and what can fake the result.
6. The report gives the count of unchecked steps.