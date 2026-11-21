#!/usr/bin/env python
"""Score predicted tree instances against the ground truth of the same cloud.

Reports coverage-weighted mean IoU, plus precision and recall of instance
matching at an IoU threshold. Ground points are excluded, because every dataset
here marks them non-tree and no method is graded on them.

Usage:
    pixi run python scripts/score.py out/<plot>_seg.npz
    pixi run python scripts/score.py <pred.npz> --gt data/ff3d_test/test_data/<plot>.ply
    pixi run python scripts/score.py <pred> --iou 0.5
"""

import argparse
import pathlib
import sys

import numpy as np

from load import load_cloud


def match(pred: np.ndarray, gt: np.ndarray, thr: float) -> dict:
    """Match predicted to ground-truth instances by best IoU over shared points."""
    keep = gt > 0
    pred, gt = pred[keep], gt[keep]
    gt_ids = np.unique(gt)
    pred_ids = np.unique(pred[pred > 0])
    if pred_ids.size == 0:
        return {"n_gt": gt_ids.size, "n_pred": 0, "miou": 0.0, "tp": 0}

    gt_size = {g: int((gt == g).sum()) for g in gt_ids}
    pred_size = {p: int((pred == p).sum()) for p in pred_ids}

    # Count every (gt, pred) pair that shares a point, without a python loop
    # over points: pack the two ids into one key and use np.unique.
    sel = pred > 0
    key = gt[sel].astype(np.int64) * (int(pred.max()) + 1) + pred[sel].astype(np.int64)
    uk, inter = np.unique(key, return_counts=True)
    pair_g = uk // (int(pred.max()) + 1)
    pair_p = uk % (int(pred.max()) + 1)

    best = {g: (0.0, 0) for g in gt_ids}
    for g, p, n in zip(pair_g, pair_p, inter):
        iou = n / (gt_size[g] + pred_size[p] - n)
        if iou > best[g][0]:
            best[g] = (float(iou), int(p))

    ious = np.array([best[g][0] for g in gt_ids])
    weights = np.array([gt_size[g] for g in gt_ids], dtype=np.float64)
    tp = int((ious >= thr).sum())
    return {
        "n_gt": int(gt_ids.size),
        "n_pred": int(pred_ids.size),
        "miou": float(ious.mean()),
        "cov_miou": float((ious * weights).sum() / weights.sum()),
        "tp": tp,
        "ious": ious,
        "gt_ids": gt_ids,
        "best": best,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pred", type=pathlib.Path)
    ap.add_argument("--gt", type=pathlib.Path, default=None, help="file holding instance_gt")
    ap.add_argument("--iou", type=float, default=0.5)
    args = ap.parse_args()

    p = load_cloud(args.pred)
    pred = p.get("instance")
    if pred is None:
        print(f"{args.pred}: no instance field")
        return 2

    if args.gt is not None:
        gt = load_cloud(args.gt)["instance"]
    elif p.get("gt") is not None:
        gt = p["gt"]  # a ForestFormer3D prediction PLY carries instance_gt
    else:
        z = np.load(args.pred)
        if "instance_gt" not in z:
            print("no instance_gt in the prediction. Pass --gt.")
            return 2
        gt = z["instance_gt"]

    if gt.shape != pred.shape:
        print(f"shape mismatch: pred {pred.shape}, gt {gt.shape}")
        return 2

    r = match(pred.astype(np.int64), gt.astype(np.int64), args.iou)
    print(f"gt instances    {r['n_gt']}")
    print(f"pred instances  {r['n_pred']}")
    print(f"mean IoU        {r['miou']:.3f}   (unweighted, over gt instances)")
    print(f"coverage mIoU   {r['cov_miou']:.3f}   (weighted by gt instance size)")
    print(f"matched @{args.iou:.2f}    {r['tp']} / {r['n_gt']}")
    print(f"  recall        {r['tp'] / max(r['n_gt'], 1):.3f}")
    print(f"  precision     {r['tp'] / max(r['n_pred'], 1):.3f}")
    worst = np.argsort(r["ious"])[:5]
    print("worst ground-truth trees:")
    for i in worst:
        g = r["gt_ids"][i]
        print(f"    gt {g:>4}  IoU {r['ious'][i]:.3f}  best pred {r['best'][g][1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
