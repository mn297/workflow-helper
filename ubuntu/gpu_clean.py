"""Unclog a slow desktop: reap orphan browsers and stale /tmp files, then free busy iGPU clients.

  python3 ~/workflow-helper/ubuntu/gpu_clean.py [seconds]      default 3, the iGPU sample length

Both monitors hang off the iGPU, so one client that keeps its gfx queue full stalls every
window. An orphan is a headless Chrome or Chromium whose driver script died, so the user's
systemd adopted it; one prompt kills them all. /tmp is a tmpfs, so a forgotten log there holds
RAM until someone deletes it: each file of STALE_MIB or more that nobody wrote for STALE_H and no
process has open gets a y/N prompt. A Chromium or Electron app whose GPU process failed to start
draws every window on the CPU and so never shows in the iGPU list; the script names it. Then each
iGPU client at OFFER or more gets
a y/N prompt: a Chromium or Electron GPU process is restarted (the browser process launches a
new one and the windows redraw), a media player is closed. Xwayland and gnome-shell cannot be
restarted here, so for them the script names the apps that drive their load.
"""

import os
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

from gpu_load import sample

OFFER = 10.0  # % of the iGPU gfx engine; restarting a client below this frees little
BROWSERS = {"chrome", "chromium", "chromium-browser", "headless_shell"}
PLAYERS = {"vlc", "spotify", "totem", "mpv", "celluloid"}
STALE_MIB = 100  # MiB of RAM; a smaller file frees too little to earn a prompt
STALE_H = 24  # h since the last write; a younger file may belong to a job that still runs


def procs() -> dict:
    out = {}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{pid}").st_uid != os.getuid():
                continue
            args = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace").split("\0")
            stat = Path(f"/proc/{pid}/stat").read_text()
        except OSError:
            continue
        args = [a for a in args if a]
        # Chromium and Electron rewrite their process title into one space-joined string.
        if len(args) == 1:
            args = args[0].split()
        # The comm field in stat may hold spaces, so split after its closing bracket.
        out[int(pid)] = (args, int(stat.rsplit(")", 1)[1].split()[1]))
    return out


def orphans(ps: dict) -> list:
    systemd = {p for p, (a, _) in ps.items() if a and a[0].endswith("systemd") and "--user" in a}
    found = []
    for pid, (args, ppid) in ps.items():
        name = Path(args[0]).name if args else ""
        if (name in BROWSERS and ppid in systemd
                and not any(a.startswith("--type=") for a in args)
                and (name == "headless_shell" or any(a.startswith("--headless") for a in args))):
            found.append(pid)
    return found


def pss_kb(pid: int) -> int:
    # PSS splits each shared page across the processes that map it, so a sum is not inflated.
    try:
        text = Path(f"/proc/{pid}/smaps_rollup").read_text()
    except OSError:
        return 0
    return next((int(x.split()[1]) for x in text.splitlines() if x.startswith("Pss:")), 0)


def tree_gib(ps: dict, roots: list) -> float:
    tree, grown = set(roots), True
    while grown:
        kids = {p for p, (_, pp) in ps.items() if pp in tree} - tree
        tree |= kids
        grown = bool(kids)
    return sum(map(pss_kb, tree)) / 2**20


def cpu_drawn(ps: dict) -> list:
    # Chromium restarts a GPU process that failed to initialise with --use-gl=disabled.
    return sorted({Path(a[0]).name for a, _ in ps.values()
                   if "--type=gpu-process" in a and "--use-gl=disabled" in a})


def tmp_in_ram() -> bool:
    mounts = Path("/proc/mounts").read_text().splitlines()
    return any(x.split()[1:3] == ["/tmp", "tmpfs"] for x in mounts)


def stale(root: str = "/tmp") -> list:
    held = set()
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            fds = os.listdir(f"/proc/{pid}/fd")
        except OSError:
            continue
        for fd in fds:
            try:
                held.add(os.readlink(f"/proc/{pid}/fd/{fd}"))
            except OSError:
                pass
    dev, old, found = os.stat(root).st_dev, time.time() - STALE_H * 3600, []
    for folder, _, names in os.walk(root):
        for n in names:
            path = os.path.join(folder, n)
            try:
                st = os.lstat(path)
            except OSError:
                continue
            ram = st.st_blocks * 512  # bytes; st_size also counts the holes of a sparse file
            if (stat.S_ISREG(st.st_mode) and st.st_dev == dev and st.st_uid == os.getuid()
                    and ram >= STALE_MIB * 2**20 and st.st_mtime < old and path not in held):
                found.append((ram, st.st_mtime, path))
    return sorted(found, reverse=True)


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def stop(pids: list) -> None:
    for p in pids:
        if alive(p):
            os.kill(p, signal.SIGTERM)
    deadline = time.monotonic() + 3
    while any(map(alive, pids)) and time.monotonic() < deadline:
        time.sleep(0.1)
    for p in filter(alive, pids):
        os.kill(p, signal.SIGKILL)


def ask(question: str, default: bool = False) -> bool:
    if not sys.stdin.isatty():
        print(f"{question} skipped: no terminal to answer")
        return False
    try:
        reply = input(f"{question} [{'Y/n' if default else 'y/N'}] ").strip().lower()
    except EOFError:
        return False
    return reply.startswith("y") if reply else default


def igpu(dt: float) -> list:
    a = sample()
    time.sleep(dt)
    b = sample()
    share = {}
    for key, v in b.items():
        pid, drv, _, eng = key
        if drv == "amdgpu" and eng == "gfx":
            share[int(pid)] = share.get(int(pid), 0) + 100 * (v - a.get(key, 0)) / (dt * 1e9)
    return sorted(((s, p) for p, s in share.items() if s >= 0.5), reverse=True)


def show(rows: list, ps: dict) -> None:
    for s, pid in rows:
        args = ps.get(pid, ([],))[0]
        print(f"  {s:6.1f}%  {pid:>8}  {Path(args[0]).name if args else '?'}")


def available() -> float:
    line = next(x for x in Path("/proc/meminfo").read_text().splitlines()
                if x.startswith("MemAvailable"))
    return int(line.split()[1]) / 2**20


def main() -> None:
    dt = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
    ram0 = available()
    ps = procs()

    dead = orphans(ps)
    if dead:
        print(f"{len(dead)} orphan headless browsers, about {tree_gib(ps, dead):.1f} GiB:")
        for p in dead:
            print(f"  {p:>8}  {next((a for a in ps[p][0] if 'user-data-dir' in a), ps[p][0][0])}")
        if ask("Kill them?", default=True):
            stop(dead)
    else:
        print("No orphan headless browsers.")

    old = stale() if tmp_in_ram() else []
    if not old:
        print(f"No stale files of {STALE_MIB} MiB or more in /tmp.")
    for ram, mtime, path in old:
        days = (time.time() - mtime) / 86400
        if ask(f"Delete {path} ({ram / 2**30:.1f} GiB of RAM, last written {days:.0f} d ago)?"):
            os.remove(path)

    for name in cpu_drawn(ps):
        print(f"{name} draws its windows on the CPU: its GPU process failed to start. Look for"
              " 'Exiting GPU process' in `journalctl --user -b` and for a bad flag in its launcher.")

    print(f"\niGPU gfx share over {dt:g} s:")
    rows = igpu(dt)
    show(rows, ps)
    acted = []
    for s, pid in rows:
        if s < OFFER or pid not in ps:
            continue
        args = ps[pid][0]
        name = Path(args[0]).name
        if "--type=gpu-process" in args:
            if ask(f"Restart {name}'s GPU process ({s:.0f} %)? Its windows flash and redraw."):
                acted.append(pid)
        elif name in PLAYERS:
            if ask(f"Close {name} ({s:.0f} %)?"):
                acted.append(pid)
        elif name == "Xwayland":
            x11 = subprocess.run(["xlsclients"], capture_output=True, text=True, check=False)
            apps = sorted({w[1] for w in map(str.split, x11.stdout.splitlines()) if len(w) > 1})
            print(f"Xwayland ({s:.0f} %) copies every frame of these X11 apps; pause the one"
                  f" that animates (WebGL tab, video, Rerun viewer): {', '.join(apps)}")
        elif name == "gnome-shell":
            print(f"gnome-shell ({s:.0f} %) composites every window; it drops once the others stop.")

    if acted:
        stop(acted)
        time.sleep(2)
        print(f"\niGPU gfx share after, over {dt:g} s:")
        show(igpu(dt), procs())
    print(f"\nRAM available: {ram0:.1f} GiB before, {available():.1f} GiB after")


if __name__ == "__main__":
    main()
