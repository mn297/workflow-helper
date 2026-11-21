#!/usr/bin/env python
"""Rerun viz for a labelled forest point cloud.

Usage:
    pixi run viz data/<file>.laz              # colour by instance id
    pixi run viz data/<file>.laz --by semantic
    pixi run viz out/pred.npz                 # a prediction written by infer.py
    pixi run viz ../../outputs/<run>/reconstructor/tree_points.npy

Accepts .las/.laz (laspy), .ply (open3d), .npy (Nx3 xyz, or Nx4 xyz+label),
and .npz (keys: xyz, instance, semantic -- any subset).
Writes an .rrd next to the input unless --serve is given.
"""

import argparse
import pathlib
import sys

import numpy as np
import rerun as rr

from load import load_cloud

# Per-point arrays that every subsample or mask must follow.
FIELDS = ("instance", "semantic", "gt")


def label_colors(labels: np.ndarray) -> np.ndarray:
    """Map each integer label to a stable color, with 0 and below rendered grey."""
    lut = {}
    for u in np.unique(labels):
        if u <= 0:
            lut[u] = np.array([110, 110, 110], dtype=np.uint8)
        else:
            # hash the label so a colour follows an instance across files
            r = np.random.default_rng(int(u) * 2654435761 % (2**32))
            lut[u] = r.integers(60, 256, size=3).astype(np.uint8)
    out = np.zeros((labels.shape[0], 3), dtype=np.uint8)
    for u, c in lut.items():
        out[labels == u] = c
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=pathlib.Path)
    ap.add_argument(
        "--by",
        default="instance",
        choices=["instance", "semantic", "height", "none"],
        help="what drives the point colour",
    )
    ap.add_argument("--max-points", type=int, default=2_000_000)
    ap.add_argument("--radii", type=float, default=0.02)
    ap.add_argument("--serve", action="store_true", help="spawn the viewer instead of writing .rrd")
    ap.add_argument(
        "--roi",
        type=pathlib.Path,
        action="append",
        default=None,
        help="int index array into the cloud (repeatable). Marks those points as "
        "one instance each. This is the format of outputs/spike_gate1/*/roi_*.npy.",
    )
    ap.add_argument("--out", type=pathlib.Path, default=None, help="where to write the .rrd")
    ap.add_argument(
        "--no-ground",
        action="store_true",
        help="drop semantic class 1 (ground) -- the FF3D convention, 1 ground 2 wood 3 leaf",
    )
    ap.add_argument(
        "--compare",
        action="store_true",
        help="a prediction .npz that also holds instance_gt logs two clouds, "
        "prediction and ground truth, side by side",
    )
    args = ap.parse_args()

    cloud = load_cloud(args.path)
    xyz = cloud["xyz"]

    # A prediction PLY carries instance_gt, so load_cloud already filled "gt".
    if args.compare and cloud.get("gt") is None:
        z = np.load(args.path) if args.path.suffix == ".npz" else {}
        if "instance_gt" not in z:
            print("  --compare found no ground truth in this file")
        else:
            cloud["gt"] = z["instance_gt"].astype(np.int32)
    if not args.compare:
        cloud.pop("gt", None)

    # An ROI file is a list of point indices, not coordinates. One label per file.
    if args.roi:
        inst = np.zeros(xyz.shape[0], dtype=np.int32)
        for i, roi_path in enumerate(args.roi, start=1):
            idx = np.load(roi_path).astype(np.int64)
            inst[idx] = i
            print(f"  roi {roi_path.name}: {idx.size} points -> label {i}")
        cloud["instance"] = inst
    n = xyz.shape[0]
    print(f"{args.path.name}: {n} points, bbox {xyz.min(0).round(2)} .. {xyz.max(0).round(2)}")
    for k in ("instance", "semantic"):
        if cloud.get(k) is not None:
            v = cloud[k]
            print(f"  {k}: {len(np.unique(v))} unique, range {v.min()}..{v.max()}")

    if args.no_ground:
        sem = cloud.get("semantic")
        if sem is None:
            print("  --no-ground ignored: no semantic field")
        else:
            keep = sem != 1
            print(f"  dropped {int((~keep).sum())} ground points")
            xyz = xyz[keep]
            n = xyz.shape[0]
            for k in FIELDS:
                if cloud.get(k) is not None:
                    cloud[k] = cloud[k][keep]

    if n > args.max_points:
        sel = np.random.default_rng(0).choice(n, args.max_points, replace=False)
        print(f"  subsampled to {args.max_points}")
        xyz = xyz[sel]
        for k in FIELDS:
            if cloud.get(k) is not None:
                cloud[k] = cloud[k][sel]

    # centre so the viewer's default camera frames the cloud
    xyz = (xyz - xyz.mean(axis=0)).astype(np.float32)

    key = None if args.by in ("height", "none") else args.by
    if key is not None and cloud.get(key) is None:
        print(f"  no '{key}' field in this file, colouring by height")
        args.by = "height"

    if args.by == "height":
        z = xyz[:, 2]
        t = (z - z.min()) / max(float(np.ptp(z)), 1e-6)
        colors = (np.stack([t, 1 - t, np.full_like(t, 0.4)], axis=1) * 255).astype(np.uint8)
    elif args.by == "none":
        colors = None
    else:
        colors = label_colors(cloud[key])

    # rr.save() REPLACES the sink, so it must come before any rr.log().
    rr.init("forest-former-test", spawn=args.serve)
    out = None
    if not args.serve:
        out = args.out or pathlib.Path("out") / (args.path.stem + ".rrd")
        out.parent.mkdir(parents=True, exist_ok=True)
        rr.save(str(out))
    gt_labels = cloud.get("gt")
    rr.log("/", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
    if gt_labels is None:
        rr.log("cloud", rr.Points3D(xyz, colors=colors, radii=args.radii), static=True)
    else:
        shift = np.array([float(np.ptp(xyz[:, 0])) * 1.2, 0.0, 0.0], dtype=np.float32)
        rr.log("pred", rr.Points3D(xyz, colors=colors, radii=args.radii), static=True)
        rr.log(
            "gt",
            rr.Points3D(xyz + shift, colors=label_colors(gt_labels), radii=args.radii),
            static=True,
        )
        print(f"  logged 'pred' and 'gt', {shift[0]:.1f} m apart on X")
    rr.rerun_shutdown()

    if out is not None:
        print(f"wrote {out}")
        print(f"view:  pixi run rerun {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
