#!/usr/bin/env python
"""Segment a forest plot into tree instances with geometry only, on the CPU.

No weights, no CUDA, no spconv. This is the free baseline that any learned
detector must beat, and it runs on the largest plots in this playground.

Method, which is the classic trunk-seed pipeline:
  1. Terrain height from the minimum z of a coarse XY grid.
  2. Drop everything below `--ground` metres above that terrain.
  3. Keep a trunk band, `--band-lo` to `--band-hi` metres above terrain.
  4. Connected components on a voxel grid of the trunk band -> one seed per stem.
  5. Assign every above-ground point to the nearest seed, inside `--max-dist`.

Step 4 merges two stems whose trunks touch, and step 5 splits a crown that
overhangs another stem. Both are the known failure modes, and both are what a
learned detector is supposed to fix.

Usage:
    pixi run seg data/ff3d_test/<plot>.ply
    pixi run seg <file> --ground 0.5 --band-lo 1.0 --band-hi 4.0 --voxel 0.3
"""

import argparse
import pathlib
import sys
import time

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from load import load_cloud


def terrain_height(xyz: np.ndarray, cell: float) -> np.ndarray:
    """Return the height of each point above a minimum-z grid of the given cell size."""
    origin = xyz[:, :2].min(axis=0)
    ij = np.floor((xyz[:, :2] - origin) / cell).astype(np.int64)
    shape = ij.max(axis=0) + 1
    flat = ij[:, 0] * shape[1] + ij[:, 1]
    ground = np.full(shape[0] * shape[1], np.inf, dtype=np.float64)
    np.minimum.at(ground, flat, xyz[:, 2])

    # Fill empty cells so a gap in the grid does not produce an infinite height.
    grid = ground.reshape(shape)
    bad = ~np.isfinite(grid)
    if bad.any():
        idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        grid = grid[tuple(idx)]
    return xyz[:, 2] - grid.reshape(-1)[flat]


def seed_clusters(pts: np.ndarray, voxel: float, min_pts: int) -> np.ndarray:
    """Label trunk-band points by connected components over a voxel occupancy grid."""
    origin = pts.min(axis=0)
    ijk = np.floor((pts - origin) / voxel).astype(np.int64)
    shape = ijk.max(axis=0) + 1
    occ = np.zeros(shape, dtype=bool)
    occ[ijk[:, 0], ijk[:, 1], ijk[:, 2]] = True
    lab, n = ndimage.label(occ, structure=np.ones((3, 3, 3), dtype=bool))
    per_point = lab[ijk[:, 0], ijk[:, 1], ijk[:, 2]]

    counts = np.bincount(per_point, minlength=n + 1)
    counts[0] = 0
    keep = counts >= min_pts
    remap = np.zeros(n + 1, dtype=np.int32)
    remap[keep] = np.arange(1, int(keep.sum()) + 1, dtype=np.int32)
    return remap[per_point]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    ap.add_argument("--cell", type=float, default=2.0, help="terrain grid cell, metres")
    ap.add_argument("--ground", type=float, default=0.5, help="drop below this height")
    ap.add_argument("--band-lo", type=float, default=1.0, help="trunk band bottom")
    ap.add_argument("--band-hi", type=float, default=4.0, help="trunk band top")
    ap.add_argument("--voxel", type=float, default=0.3, help="seed voxel size")
    ap.add_argument("--min-seed", type=int, default=60, help="drop seeds under this size")
    ap.add_argument("--max-dist", type=float, default=6.0, help="assignment radius, metres")
    args = ap.parse_args()

    t0 = time.time()
    cloud = load_cloud(args.path)
    xyz = cloud["xyz"].astype(np.float64)
    print(f"{args.path.name}: {xyz.shape[0]} points")

    hgt = terrain_height(xyz, args.cell)
    above = hgt >= args.ground
    print(f"  above ground: {int(above.sum())}  ({int((~above).sum())} dropped)")

    band = above & (hgt >= args.band_lo) & (hgt <= args.band_hi)
    if band.sum() < args.min_seed:
        print(f"  trunk band holds {int(band.sum())} points. Lower --band-lo.")
        return 1

    seeds = seed_clusters(xyz[band], args.voxel, args.min_seed)
    n_seed = int(seeds.max())
    print(f"  seeds: {n_seed} from {int(band.sum())} trunk-band points")
    if n_seed == 0:
        print("  no seed survived --min-seed. Lower it.")
        return 1

    # Assign in XY only. A crown point sits 30 m above its own trunk band, so a
    # 3D nearest-neighbour leaves the whole canopy unassigned.
    seed_xyz = xyz[band][seeds > 0]
    seed_lab = seeds[seeds > 0]
    tree = cKDTree(seed_xyz[:, :2])
    dist, near = tree.query(xyz[above][:, :2], distance_upper_bound=args.max_dist, workers=-1)

    inst = np.zeros(xyz.shape[0], dtype=np.int32)
    hit = np.isfinite(dist)
    idx = np.flatnonzero(above)[hit]
    inst[idx] = seed_lab[near[hit]]
    print(f"  assigned: {int((inst > 0).sum())}  unassigned above ground: {int((~hit).sum())}")

    sizes = np.bincount(inst, minlength=n_seed + 1)[1:]
    order = np.argsort(-sizes)[:10]
    for i in order:
        if sizes[i]:
            print(f"    instance {i + 1:>4}  {sizes[i]:>9} pts")

    out = args.out or pathlib.Path("out") / f"{args.path.stem}_seg.npz"
    out.parent.mkdir(parents=True, exist_ok=True)
    save = {"xyz": xyz.astype(np.float32), "instance": inst}
    if cloud.get("instance") is not None:
        save["instance_gt"] = cloud["instance"].astype(np.int32)
    if cloud.get("semantic") is not None:
        save["semantic"] = cloud["semantic"].astype(np.int32)
    np.savez_compressed(out, **save)
    print(f"wrote {out}  ({time.time() - t0:.1f} s)")
    print(f"view:  pixi run viz {out} --by instance")
    return 0


if __name__ == "__main__":
    sys.exit(main())
