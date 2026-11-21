---
description: Generate deep-research prompt (Perplexity/GPT/Gemini) from a problem statement
model: opus
---

# Deep Research Prompt Generator

Take user's problem statement + produce single self-contained prompt ready to paste into Perplexity Pro, ChatGPT Deep Research, Gemini Deep Research, or Claude w/ web.

## Steps

1. **Read mentioned files fully** (no offset/limit) if user references any.

2. **Extract problem skeleton** from user input:
   - Core question / decision being made
   - Domain (technical field, sub-field)
   - Known constraints (budget, latency, license, sensors, deployment target)
   - What user already tried / ruled out
   - Time horizon (must be SOTA 2024-2026? historical OK?)
   - Deliverable shape (shortlist? comparison table? working repo? benchmark numbers?)

3. **If 2+ critical fields missing**, ask user inline (max 3 questions). Otherwise infer + flag assumptions in prompt.

4. **Emit prompt using template below.** Wrap in fenced ``` block so user can copy clean.

5. After prompt, give 1-line meta: which research tool fits best (Perplexity = link-heavy survey, ChatGPT DR = synthesis report, Gemini DR = long-doc generation, Claude+web = code-aware reasoning).

## Template

````
Conduct deep research on the following problem. Return a structured report, not chat.

# PROBLEM
<one-paragraph statement of the core question / decision>

# CONTEXT
- Domain: <field + sub-field>
- Constraints: <hard requirements — license, latency, hardware, data, deployment>
- Already known / ruled out: <what user has tried or rejected and why>
- Time window: <e.g. "prefer 2024-2026 SOTA; cite older only if still canonical">

# RESEARCH AXES
Break investigation into N parallel sub-questions. For each:
1. <sub-question 1> — what to compare, what metrics matter
2. <sub-question 2> — ...
3. <sub-question N> — ...

# INTERSECTION / TRADE-OFFS
- How do axes interact? Which combinations are dominant?
- Where does each candidate fail? (failure modes, edge cases)
- Open-source vs commercial vs paper-only — flag each

# DELIVERABLE FORMAT
For each candidate solution return:
- Name + 1-line description
- Paper link (arxiv) + github link + license + last-commit date
- Required inputs / hardware
- Reported benchmark numbers (cite dataset + metric exactly)
- "Use when…" recommendation
- "Avoid when…" failure mode

Then a ranked shortlist (top 3-5) with justification, and flag any 2025-2026 work that displaces prior SOTA.

# OUT OF SCOPE
<things explicitly NOT to research — saves tokens>

# SOURCES
Prefer: arxiv, github READMEs, official project pages, benchmark leaderboards (Papers With Code), conference proceedings (CVPR/NeurIPS/ICRA/etc relevant to domain).
Avoid: marketing blog posts, listicles, unverified claims.
````

## Notes

- Keep prompt under ~400 lines — research tools degrade past that.
- Use exact technical terms from user's input verbatim (avoid translation drift).
- If user gave a file w/ shortlist already (like `pose_estimation.md`), inline the existing candidates as "already considered" so research tool extends instead of duplicating.
- After delivering, ask user if they want it saved to a markdown file beside the source problem doc.
