"""Check which /tmp files and which CPU-drawn apps gpu_clean reports.

  python3 ~/workflow-helper/ubuntu/test_gpu_clean.py
"""

import os
import tempfile
import time

import gpu_clean


def test_stale() -> None:
    gpu_clean.STALE_MIB = 1
    two_days = time.time() - 48 * 3600
    with tempfile.TemporaryDirectory(dir="/tmp") as d:
        def make(name: str, mib: int, old: bool = True, sparse: bool = False) -> str:
            path = os.path.join(d, name)
            with open(path, "wb") as f:
                f.truncate(mib * 2**20) if sparse else f.write(b"x" * mib * 2**20)
            if old:
                os.utime(path, (two_days, two_days))
            return path

        want = make("old.log", 2)
        make("fresh.log", 2, old=False)
        make("small.log", 0)
        make("sparse.log", 64, sparse=True)
        with open(make("held.log", 2)):
            assert [p for _, _, p in gpu_clean.stale(d)] == [want]


def test_cpu_drawn() -> None:
    gpu = ["/snap/opera/521/usr/lib/x86_64-linux-gnu/opera/opera", "--type=gpu-process"]
    ps = {1: (gpu + ["--ozone-platform=wayland", "--use-gl=disabled"], 0),
          2: (["/usr/share/cursor/cursor", "--type=gpu-process", "--ozone-platform=wayland"], 0),
          3: (["/snap/opera/521/usr/lib/x86_64-linux-gnu/opera/opera", "--type=renderer"], 1),
          4: ([], 0)}
    assert gpu_clean.cpu_drawn(ps) == ["opera"]


if __name__ == "__main__":
    test_stale()
    test_cpu_drawn()
    print("ok")
