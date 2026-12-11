---
name: paper-playground
disable-model-invocation: true
description: 'Build a self-contained playground for a research paper or its repository: a local environment, real benchmark data, pretrained weights, a viewer, a free baseline, and a working inference command. Use when the user names a paper, an arXiv id, or a model repository and wants to run it, try it, test it, reproduce it, or play with it locally.'
---

# paper-playground

Turn a paper into something the user can run tonight. Everything lands in one
directory. Nothing touches the host project.

## The rule that matters most

**Never report a blocker you did not test.** A maintainer's "CUDA 12 is not
supported", an open issue, and a pinned old version are statements about
upstream support. They are not measurements of this machine. Probe the claim
with ten lines of code before you repeat it. Say "tested here" or "untested",
and never blur the two.

## Layout

```
<playground>/
  pixi.toml            light env: viewer, readers, scorer. No CUDA.
  .gitignore           ignore data/ weights/ out/ repo/ .venv-*/ .pixi/
  README.md            tested facts only
  scripts/             get_data.sh get_weights.sh peek viz score baseline run_<model>.sh
  shims/               pure-language stand-ins for dead dependencies
  notes/               install.md, the reproducible command list
  data/ weights/ out/ repo/   all ignored
```

Track the scripts, the shims, and the notes. Ignore every heavy artifact.

## Workflow

1. **Facts, in parallel.** Dispatch subagents: one for the repository (install
   pins, entry point, input and output schema, checkpoint URLs), one for the
   data (direct download URLs, sizes, label field names, licenses). Tell them to
   report tested facts and to flag anything behind a login.
2. **Environment.** A light default env that needs no GPU, plus a separate heavy
   env for inference. The user must get value before the hard install lands.
3. **Data and weights.** Idempotent shell scripts, one target per dataset, a
   size and license table in the header. Resume with a `.part` file.
4. **Reader and viewer first.** Load one real file and render it before any
   model exists. This validates the schema and gives the user something to see.
5. **A free baseline.** Something with no weights that solves the task badly.
   This is the number the model must beat, and it works while the install is
   still failing.
6. **A scorer you own.** Do not trust the repository's evaluator. They break.
7. **Then the model.** See [REFERENCE.md](REFERENCE.md) for dependency
   archaeology, shimming, and the silent-failure check.
8. **README.** Only what you ran. Mark every number with the file it came from.

## Verify the output, always

An exit code of 0 and an output file are not success. Find one invariant that a
broken run cannot fake — an instance count, a non-degenerate histogram, a score
spread — and check it in a `verify` subcommand. A model whose weights failed to
load still writes a plausible file.

## Naming

Ask for a directory only if the user gave none. Default to
`experiments/<short-model-name>-test`.

See [REFERENCE.md](REFERENCE.md) for the install playbook and the trap list.
