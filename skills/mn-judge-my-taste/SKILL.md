---
name: mn-judge-my-taste
description: Judge my taste from how I worked with you. Read my prompts, my pushback, my own drafts and what I left alone, then report which habits to keep and which to criticize, each with the evidence and what it cost. Use when I say "judge my taste", "extract my taste", "what did you learn about how I work", "criticize how I worked", "what are my bad habits", "my strengths and weaknesses", "what kind of engineer am I", "retro on me", or ask for feedback on me and not on the code. Also use when I point at a file, a PR or a transcript and ask what it says about my taste. Not for a code review (code-review) and not for saving one preference I just stated (memory).
argument-hint: "[this session (default), or files, a PR, a transcript]"
---

# Judge my taste

Tell me what my choices say about my taste, and whether that taste is good. I want the good parts named
so they can become rules. I want the bad parts criticized, even when they are what I asked for. Then
type me: what kind of worker those choices make me, and at what level. A report that only describes me,
or only agrees with me, is a failed report.

Scope: $ARGUMENTS

With nothing passed, the scope is this conversation.

## What counts as taste

Taste is a choice I made when another choice was open. Look for it in seven places:

| Place | Example |
|---|---|
| What I asked for | "show me the changes" before "apply" |
| What I pushed back on | "is that added complexity?" |
| What I renamed or reworded | `rows` to `sequence` |
| What I took without a question | a patch, a number, a label |
| What I left alone | a defect you put a number on, and I never came back to it |
| What my own draft looks like | names, density, comments, stale text |
| What my written rules say | a skill, a `CLAUDE.md` line or a memory of mine, next to what I did |

Silence is evidence. The fourth and fifth rows are where bad taste hides, because nothing I said marks them.

A fact about me is not taste (my OS, my project). A mood is not taste. A choice that I had no room to
make differently is not taste: say so and leave it out.

## How to judge

- **Evidence or nothing.** Each line quotes my words as I typed them, or names a file and line, or gives
  a number from the session. If you cannot point at it, drop the line.
- **Judge by consequence.** Good taste made the result more true, simpler, or cheaper to change. Bad
  taste cost turns, hid a defect, caused a revert, or made the work harder to read. Give the cost when
  you can count it: turns, millimetres, lines, a revert.
- **Different from your default is not bad.** If I chose against your habit and nothing went wrong, that
  is not a criticism. If it went well, it is a keep.
- **What I want can be wrong.** When I ask for something and it is bad taste, say it is bad taste and why.
  Do not turn it into a preference to respect.
- **Find the contradictions.** Set what I demand of you, and what my written rules say, next to what I
  accept in my own draft and what I did. A rule I apply to your work and not to mine is the most useful
  line in the report.
- **Give the rival explanation.** For the heaviest criticism, name the reading that clears me: a side
  task, a deadline, a thing I knew and you did not. Say what evidence would tell the two readings apart.
- **Keep my faults and yours apart.** If I looked sharp because I caught your mistake, say that the
  mistake was yours. Do not list your error as my flaw, and do not soften a criticism of me by blaming
  yourself.
- **Mark the sample.** One session is small. Say "once" or "three times". With the ledger, say "also on
  2026-11-20". Do not build a personality from one message.
- **No praise.** A keep is a rule that a later session can apply, written as a rule. It is not a compliment.
- **Rank criticism by cost**, the most expensive first.

## The report

Answer in chat, in this order. Keep each line to one or two sentences. Open with one line on the
sample: how many sessions and messages, and which of my files you read.

1. **Keep.** A table: the taste as a rule, then the evidence.
2. **Criticize.** A numbered list, most costly first. Each item: the habit in bold, the evidence, the
   cost, and a **counter-move**: what you should do the next time you see me do it.
3. **Profile.** How I think, where I am strong and weak, and what type of worker I was in this sample.
   Build it as "The profile" below says.
4. **Where it goes.** For each keep, the place that would make it stick: one of my skills (name it), a
   `CLAUDE.md`, a memory, or nowhere. One line each.

Then stop. Do not offer to fix the bad habits in the current work unless I ask.

## The profile

A keep or a criticism is one habit. The profile is the person who produces them. Build it from the same
evidence, in this order.

1. **Tally.** Sort my messages by what each one was about: the idea, the name, the structure, the
   result, the risk, the user of the thing, the schedule, the tooling. Give the counts in one line. A
   zero is a finding.
2. **How I think.** Three to five habits of thought, one line each with its evidence. Find them with the
   lenses below.
3. **Strengths and weaknesses.** Two tables of traits. A trait explains two or more lines of Keep or
   Criticize: cite them by number, and add only what the trait bought or cost. A trait that helped and
   hurt goes in both tables: say that it is one trait.
4. **Types.** Say who I worked like, as "Types" below says.
5. **Underneath.** Two or three sentences that explain parts 1 to 4 at once.
6. **One change, one prediction.** Name the single change with the largest return, and the first moment
   of a session where it applies. Then predict one thing I will do next session, in words a later run
   can check.

### Lenses

The lenses are prompts, not a form. Use the ones the evidence answers. Add your own when the session
shows a pattern that none of them names.

- The order I work in: the idea first, or the failing number first.
- What holds my attention and what I read past: ideas, names, anomalies, people, deadlines.
- What I open and what I close.
- When I abstract: before the second use, or after it.
- What I check myself and what I hand to you.
- How I take a correction: argue, test, or absorb.
- What I demand of your output against what I put in my input.
- What I ask before a change that can break something.
- Where my written rules and my behaviour part ways.

### Types

A type is a comparison to a kind of worker the reader already knows. Choose the comparisons yourself:
the ones that predict the most about me. Three kinds often pay. They are a start, not the list.

- **An archetype**: "a researcher writing a survey", "a staff engineer in a design review", "a first-year
  PhD student", "a founder before a demo". What I treated as the deliverable usually decides it.
- **A level per skill**: junior, mid, senior or principal, on naming, design, scoping, verification,
  debugging, or any skill the session shows. Junior takes the first answer and polishes what is visible.
  Senior states the check before the change, and closes what they open. Principal chooses which problem
  is worth the session, and names the number that decides it.
- **An intuition per kind**: good, bad or not tested, for product, numbers, systems, risk, or any kind
  the session shows. It is good when my question or my guess went to the thing that turned out to
  matter, before a result showed it.

Each type line gives the type, two pieces of evidence, where the comparison breaks, and **the move not
made**: what the next level up, or the opposite type, does at that same moment.

- **A type is how I worked in this sample.** Write "worked like a researcher here, in 11 messages". Who I
  am takes the ledger: the same type on three dates is a trait, and a type that flips between dates
  gets a line of its own.
- **Type per skill.** "Senior on naming, junior on verification" is the normal result. One level for all
  of me hides the useful line.
- **A type must cut.** "Detail-oriented" fits anyone and predicts nothing. Keep a type only when another
  person, in the same session, would have earned a different one.
- **Two pieces of evidence, or write "not seen".**
- **Harsh and flattering types take the same evidence and the same plain words.** "Too much like a
  junior dev on verification" is a valid line. So is "principal on scoping", when the evidence is there.

## The ledger

`~/.local/share/mn-judge-my-taste/ledger.md` holds what earlier runs found. It lives outside the skill
folder, because that folder is a symlink into the workflow-helper repo and the ledger must stay out of
git. If the file does not exist, create it on the first save.

- **Before you judge**, read it. An item you see again is stronger evidence than a new one: say so, with
  the earlier date. Check each open prediction against this session, and mark it held or failed with
  the date.
- **A new finding that contradicts the ledger** is worth a line of its own: my taste moved, or it is not
  consistent.
- **After the report**, ask once which lines to save. Write only those. For a line already there, add the
  date and raise its count. Never delete a line: if I reject one, mark it rejected with the date and my
  reason.
- Keep quotes short, and keep project secrets and other people's names out of it.

A ledger entry has this shape. `Kind` is `keep`, `criticize`, `type` or `prediction`:

```markdown
### Labels must match what the code does
- Kind: keep
- Seen: 1 (2026-11-20, b2_ws mj4)
- Evidence: asked "are we using TSR?" three ways until the answer was "no, one hard-coded axis".
- Counter-move or home: mn-code-shape
```

## Other scopes

- **Files or a PR.** The evidence is the artifact alone: names, structure, comments, what is stale, what
  the history shows I changed my mind on. Say that no interaction was seen, so the "took without a
  question" and "left alone" rows are empty.
- **A transcript.** Same as a session. Quote with the turn or the line.
