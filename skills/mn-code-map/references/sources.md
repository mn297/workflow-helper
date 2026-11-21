# Sources

The practice this skill draws on, checked on 2026-10-16. Read this file only
when the user asks where an idea comes from, or when you want to extend the
skill.

| Source | What it is | The idea this skill takes |
|---|---|---|
| matklad, ARCHITECTURE.md, https://matklad.github.io/2021/02/06/ARCHITECTURE.md.html | A short file that maps a codebase for a new contributor | "A map of a country, not an atlas of maps of its states." Name files and types, do not link them. State invariants, especially those expressed as an absence. |
| rust-analyzer architecture, https://github.com/rust-lang/rust-analyzer/blob/master/docs/book/src/contributing/architecture.md | The reference example of matklad's format | The density of one map for a large project |
| Chromium, "Life of a URL Request", https://chromium.googlesource.com/chromium/src/+/HEAD/net/docs/life-of-a-url-request.md | One request followed through every layer | The lanes: trace one real run in data-flow order |
| C4 model, https://c4model.com/diagrams/code | A four-level diagram model | Code-level diagrams only for the most complex part. One flow diagram, no class diagrams. |
| arc42, https://arc42.org/overview | An architecture documentation template | Risks and technical debt as a fixed section: the gaps section |
| Diátaxis, https://diataxis.fr/explanation/ | Four kinds of docs | Keep the lookup tables (inventory, presets) apart from the "why" prose |
| CodeTour, https://github.com/microsoft/codetour | Guided tours of a repo pinned to a git ref | Pin the page to a commit and detect drift |
| Aider repo map, https://aider.chat/docs/repomap.html | A tree-sitter graph of the repo, ranked | Files that many others import are the spine of the code |
| CodeWiki, ACL 2026, https://arxiv.org/abs/2510.24428 | Generated repository docs and the CodeWikiBench benchmark | Entry points are files nothing imports. Grade docs with a rubric of 0/1 questions. |
| DocAgent, https://github.com/facebookresearch/DocAgent | Reader, searcher, writer and verifier agents | A verifier pass: every claim must resolve in the code |
| codebase-onboarding, https://github.com/affaan-m/everything-claude-code | An onboarding-guide skill | "Verify, don't guess" and the "I want to... / look at..." table |
| architecture-md skill, https://github.com/caidanw/skills/tree/main/architecture-md | An ARCHITECTURE.md skill | Its last check: can a newcomer find the thing that does X from the doc alone? |
| PocketFlow Tutorial-Codebase-Knowledge, https://github.com/The-Pocket/PocketFlow-Tutorial-Codebase-Knowledge | A codebase tutorial generator | A hard cap of about 10 concepts |
| code2flow, https://github.com/scottrogowski/code2flow | Call graphs from source | A perfect Python call graph is not possible. Use call graphs to check the diagram, not as the figure. |
| "Evaluating AGENTS.md", https://arxiv.org/abs/2602.11988 | A study of context files for coding agents | Context files did not generally raise task success and cost more than 20 % more tokens. A map is for people first. |
