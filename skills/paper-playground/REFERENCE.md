# paper-playground reference

The install playbook, and the traps that cost real time.

## 1. Dependency archaeology

A research repository pins a stack that is two to four years old. Do not try to
reproduce that stack. Find out which dependencies the **active code path**
actually executes, then decide one of three fates for each.

Read the code to classify. The config file names the model class. Follow that
class to its `forward` or `predict`, and record every external symbol it calls.

| Fate | When | Cost |
|---|---|---|
| Keep the real package | A published wheel exists for your platform | Minutes |
| Shim it | The package is dead, and the active path uses it for data handling, not for math | An hour |
| Build from source | No wheel, and the code is on the hot path | Hours, and it can fail |

The important split is **layer against utility**. A dependency used for
voxelization, collation, indexing, or file conversion is a utility, and a shim
is safe. A dependency that owns a neural layer, a kernel, or a loss is not
shimmable, because a wrong reimplementation returns plausible numbers.

## 2. How to write a safe shim

A shim must fail loudly for everything it does not implement.

- Implement the functions the active path calls, and unit-test them against a
  reference implementation or a hand-computed case.
- For every other public name, define a class whose `__init__` raises. If the
  code ever reaches it, the run stops instead of producing wrong output.
- Put the shim directory first on the module search path. Do not install it.
- A `sitecustomize.py` on that path runs in worker processes too, which is where
  library-default changes belong.

Worked example, verified: ForestFormer3D needs MinkowskiEngine only as a
voxelizer, so about 60 lines of torch replaced it, and every Minkowski layer
became a class that raises. The backbone was a different library entirely.

## 3. Probing a platform claim

Before you accept that a library cannot run on the hardware, run the smallest
real operation it offers.

```python
# ten lines that settle an open issue thread
import torch, spconv.pytorch as sp
x = sp.SparseConvTensor(feats.cuda(), idx.cuda(), [32, 32, 32], 1)
print(sp.SubMConv3d(4, 8, 3, indice_key="s0").cuda()(x).features.shape)
```

A missing wheel for your exact CUDA version usually does not matter. A wheel one
minor version below often works. Test it.

## 4. The silent-failure check

This is the trap that wastes a whole session, because every signal says success.

Known shapes:

- Two libraries each transform a checkpoint layout, so every weight is rejected.
  The model then runs on random initialization. The loader prints a warning to
  the console, the log file records nothing, the process exits 0, and it writes
  a complete output file.
- A preprocessing step silently drops every label, so a metric reads high
  because the trivial class dominates.
- A file is written from one tile while the metric reads the whole scene.

Defenses, in order:

1. Pick an invariant a broken run cannot fake. Prefer a count of the thing the
   model is supposed to find, not an accuracy.
2. Write it as a `verify` subcommand, and call it at the end of every run.
3. Keep a known-bad artifact and confirm that `verify` rejects it.
4. Compare against your own baseline. A model that ties the baseline is a bug
   until proven otherwise.

## 5. Scoring

Write the scorer yourself, over the output file.

- Match predicted to true objects by best IoU, and report both the unweighted
  mean and the size-weighted mean. They diverge when small objects are missed.
- Report counts next to the scores. "47 predicted against 52 true" catches
  errors that a mean hides.
- Vectorize the pair counting. Pack two integer ids into one key and use a
  unique-with-counts call. A python loop over points is unusable at scale.
- If the prediction file carries its own truth column, read it from there. Point
  order is not guaranteed to match the input file.

## 6. Data

- Prefer the archive the paper trained on. A demo tile proves the reader works,
  and it proves nothing about the model.
- Record for each source: direct URL, download size, unpacked size, sensor or
  modality, format, and license.
- Different datasets in one field use different field names and different label
  integers for the same concept. Write the mapping into the loader, and print it.
- Skip a field that holds one constant value, and fall through to the next
  candidate. A dataset can leave a standard field empty and carry the real
  labels somewhere else.
- **Licenses reach a derivative model.** Note copyleft and non-commercial terms
  next to each download, because they decide what can ship later.

## 7. Subagent briefs

Give a research subagent the facts you already have, and forbid restating them
as findings. Ask for: exact URLs, exact version pins, the entry point command,
the input and output schema, and an explicit statement of what could not be
verified.

Give an install subagent a hard goal ("produce a prediction file"), the hardware
facts you tested yourself, an ordered strategy, and a rule that it must report
verbatim error text rather than a summary. Tell it which files it may not touch.

## 8. README discipline

- Separate "tested here" from "reported upstream" in the text, not just in tone.
- Put the measured numbers in a table with the plot or input they came from.
- Write the caution before the command it applies to, not after.
- When a claim turns out wrong, replace it and say what the measurement was. A
  stale warning is worse than no warning.
