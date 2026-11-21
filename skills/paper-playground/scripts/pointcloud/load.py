"""One loader for every cloud format this playground touches.

Returns a dict: {"xyz": (N,3) float32, "instance": (N,) int32 | None,
                 "semantic": (N,) int32 | None}
"""

import pathlib

import numpy as np

# LAS/LAZ extra-dimension names seen in the forest datasets, in priority order.
INSTANCE_FIELDS = ("treeID", "TreeID", "treeid", "instance", "InstanceID", "PredInstance")
SEMANTIC_FIELDS = ("classification", "label", "semantic", "SemanticID", "PredSemantic")

# Each dataset numbers its semantic classes differently. Printed by peek.py.
SEMANTIC_SCHEMES = {
    "ff3d": "1 ground, 2 wood, 3 leaf",
    "forinstance": "0 unclassified, 1 low-vegetation, 2 terrain, 3 out-points, "
    "4 stem, 5 live branches, 6 woody branches",
    "nibio_mls": "1 ground, 2 vegetation, 3 lying deadwood, 4 stem",
    "treelearn": "2 non-tree, 3 unlabelled, 4 tree",
}


def _from_las(path: pathlib.Path) -> dict:
    import laspy

    las = laspy.read(str(path))
    xyz = np.stack([las.x, las.y, las.z], axis=1).astype(np.float32)
    names = set(las.point_format.dimension_names)
    out = {"xyz": xyz, "instance": None, "semantic": None}
    for f in INSTANCE_FIELDS:
        if f in names:
            out["instance"] = np.asarray(las[f]).astype(np.int32)
            break
    # NIBIO_MLS carries its semantics in an extra byte named `label` and leaves
    # the standard `classification` field all zero, so skip a constant field.
    for f in SEMANTIC_FIELDS:
        if f not in names:
            continue
        v = np.asarray(las[f]).astype(np.int32)
        if v.min() == v.max() == 0:
            print(f"  las: '{f}' is all zero, trying the next field")
            continue
        out["semantic"] = v
        print(f"  semantic from '{f}'")
        break
    print(f"  las dims: {sorted(names)}")
    return out


def _from_ply(path: pathlib.Path) -> dict:
    """PLY, including the ForestFormer3D / ForAINetV2 flavour.

    FF3D input  : float x,y,z + int semantic_seg + int treeID
    FF3D output : float x,y,z + int semantic_pred + int instance_pred + float score
                  (+ semantic_gt, instance_gt, always appended)
    semantic_seg is 1-based: 1 ground, 2 wood, 3 leaf.
    treeID is 0 for non-tree, >= 1 for an instance.
    """
    from plyfile import PlyData

    ply = PlyData.read(str(path))
    v = ply["vertex"].data
    names = list(v.dtype.names)
    print(f"  ply fields: {names}")
    xyz = np.stack([v["x"], v["y"], v["z"]], axis=1).astype(np.float32)
    out = {"xyz": xyz, "instance": None, "semantic": None}
    for f in ("treeID", "instance_pred", "instance_gt") + INSTANCE_FIELDS:
        if f in names:
            out["instance"] = np.asarray(v[f]).astype(np.int32)
            print(f"  instance from '{f}'")
            break
    for f in ("semantic_seg", "semantic_pred", "semantic_gt") + SEMANTIC_FIELDS:
        if f in names:
            out["semantic"] = np.asarray(v[f]).astype(np.int32)
            print(f"  semantic from '{f}'")
            break
    if "score" in names:
        out["score"] = np.asarray(v["score"]).astype(np.float32)
    # A ForestFormer3D prediction carries its own ground truth, in point order.
    if "instance_gt" in names and out["instance"] is not None:
        out["gt"] = np.asarray(v["instance_gt"]).astype(np.int32)
    return out


def _from_npy(path: pathlib.Path) -> dict:
    a = np.load(path)
    if a.ndim != 2 or a.shape[1] < 3:
        raise ValueError(f"{path}: expected (N,>=3), got {a.shape}")
    out = {"xyz": a[:, :3].astype(np.float32), "instance": None, "semantic": None}
    if a.shape[1] >= 4:
        out["instance"] = a[:, 3].astype(np.int32)
    if a.shape[1] >= 5:
        out["semantic"] = a[:, 4].astype(np.int32)
    return out


def _from_npz(path: pathlib.Path) -> dict:
    z = np.load(path)
    print(f"  npz keys: {list(z.keys())}")
    out = {"xyz": z["xyz"].astype(np.float32), "instance": None, "semantic": None}
    for k in ("instance", "instance_id", "pred_instance"):
        if k in z:
            out["instance"] = z[k].astype(np.int32)
            break
    for k in ("semantic", "semantic_id", "pred_semantic"):
        if k in z:
            out["semantic"] = z[k].astype(np.int32)
            break
    return out


def _from_txt(path: pathlib.Path) -> dict:
    a = np.loadtxt(path)
    return _from_npy_array(a)


def _from_npy_array(a: np.ndarray) -> dict:
    out = {"xyz": a[:, :3].astype(np.float32), "instance": None, "semantic": None}
    if a.shape[1] >= 4:
        out["instance"] = a[:, 3].astype(np.int32)
    return out


_READERS = {
    ".las": _from_las,
    ".laz": _from_las,
    ".ply": _from_ply,
    ".npy": _from_npy,
    ".npz": _from_npz,
    ".txt": _from_txt,
}


def load_cloud(path: pathlib.Path) -> dict:
    path = pathlib.Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    reader = _READERS.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"{path.suffix}: no reader. Known: {sorted(_READERS)}")
    return reader(path)
