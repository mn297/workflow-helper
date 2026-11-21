#!/usr/bin/env python
"""Print the point count, extent, and label histogram of a cloud file.

Reads only. No viewer and no GPU.

Usage: pixi run peek data/<file>.laz
"""

import pathlib
import sys

import numpy as np

from load import SEMANTIC_SCHEMES, load_cloud


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = pathlib.Path(sys.argv[1])
    c = load_cloud(path)
    xyz = c["xyz"]
    print(f"file      {path}  ({path.stat().st_size / 1e6:.1f} MB)")
    print(f"points    {xyz.shape[0]}")
    print(f"bbox min  {np.round(xyz.min(0), 3)}")
    print(f"bbox max  {np.round(xyz.max(0), 3)}")
    print(f"extent    {np.round(xyz.max(0) - xyz.min(0), 3)} (metres, if the file is metric)")
    for k in ("instance", "semantic"):
        v = c.get(k)
        if v is None:
            print(f"{k:9} -")
            continue
        u, counts = np.unique(v, return_counts=True)
        print(f"{k:9} {len(u)} unique, min {v.min()} max {v.max()}")
        order = np.argsort(-counts)[:10]
        for i in order:
            print(f"    id {u[i]:>6}  {counts[i]:>9} pts")
    if c.get("semantic") is not None:
        print("\nsemantic schemes, one per dataset:")
        for name, scheme in SEMANTIC_SCHEMES.items():
            print(f"  {name:12} {scheme}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
