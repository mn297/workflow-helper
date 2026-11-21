# Point-cloud starter bundle

A working 3D instance-segmentation playground, copied from the ForestFormer3D
build that this skill is drawn from. Copy the files into `<playground>/scripts/`
and edit. They are a starting point, not a library.

| File | Purpose |
|---|---|
| `load.py` | One reader for `.ply`, `.las`, `.laz`, `.npy`, `.npz`, `.txt`. Holds the per-dataset label-field map. |
| `peek.py` | Point count, extent, and label histogram. No viewer and no GPU. |
| `viz.py` | Writes a rerun `.rrd`. Colors by instance, class, or height. `--compare` renders a prediction beside its truth. |
| `score.py` | Instance IoU: unweighted mean, size-weighted mean, and matches at a threshold. |
| `segment_baseline.py` | The free baseline: terrain, trunk band, connected components, nearest seed in XY. No weights. |

`pixi.toml` needs only: python 3.10, numpy, scipy, and the pypi packages
`rerun-sdk`, `laspy[lazrs]`, `plyfile`.

Two things these files get right that a rewrite usually gets wrong:

- **Assign in XY, not in 3D.** A crown point sits far above its own trunk, so a
  3D nearest-neighbour search leaves the whole canopy unassigned.
- **`rr.save()` replaces the sink.** Call it before any `rr.log()`, or the file
  comes out empty.

For a different modality, keep the shape and replace the contents: one loader,
one `peek`, one viewer, one scorer, one baseline.
