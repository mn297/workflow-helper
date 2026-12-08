#!/usr/bin/env python3
"""Install this folder's keybindings.json and settings.json into VS Code-family IDEs.

    python3 install.py                       every IDE whose config folder exists
    python3 install.py antigravity cursor    only these (creates missing folders)

keybindings.json replaces the IDE's file. settings.json merges in: its keys win
and its lists add their missing items. A settings.json with comments is only read,
never rewritten, so the script prints the keys to merge by hand. Every file it
changes gets a timestamped .bak copy first.
"""

import filecmp
import json
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = Path.home() / ".config"
IDES = {
    "cursor": CONFIG / "Cursor" / "User",
    "antigravity": CONFIG / "Antigravity IDE" / "User",
    "code": CONFIG / "Code" / "User",
}


def load_jsonc(text: str) -> dict:
    """Parse settings text that may hold comments and trailing commas, as VS Code allows."""
    # Strings match first, so a "//" inside a URL stays.
    text = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", text, flags=re.S)
    # shortcut: also drops a comma before } or ] inside a string; only read results depend on it.
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", text).strip() or "{}")


def merge(current: dict, shared: dict) -> dict:
    """Return current with shared's keys set and shared's list items appended where missing."""
    out = dict(current)
    for key, value in shared.items():
        if isinstance(value, list) and isinstance(out.get(key), list):
            out[key] = out[key] + [x for x in value if x not in out[key]]
        else:
            out[key] = value
    return out


def backup(path: Path) -> None:
    if path.exists():
        shutil.copy2(path, path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}"))


def install(name: str, user: Path) -> None:
    user.mkdir(parents=True, exist_ok=True)
    keys = user / "keybindings.json"
    if keys.exists() and filecmp.cmp(keys, HERE / "keybindings.json", shallow=False):
        print(f"{name}: keybindings.json already current")
    else:
        backup(keys)
        shutil.copyfile(HERE / "keybindings.json", keys)
        print(f"{name}: installed {keys}")

    settings = user / "settings.json"
    text = settings.read_text() if settings.exists() else ""
    current = load_jsonc(text)
    merged = merge(current, load_jsonc((HERE / "settings.json").read_text()))
    if merged == current:
        print(f"{name}: settings.json already current")
        return
    try:
        json.loads(text.strip() or "{}")
    except ValueError:
        todo = {k: v for k, v in merged.items() if current.get(k) != v}
        print(f"{name}: {settings} has comments; merge by hand:\n{json.dumps(todo, indent=4)}")
        return
    backup(settings)
    settings.write_text(json.dumps(merged, indent=4) + "\n")
    print(f"{name}: merged settings into {settings}")


def main(argv: list[str]) -> int:
    if {"-h", "--help"} & set(argv):
        print(__doc__)
        return 0
    unknown = [n for n in argv if n not in IDES]
    if unknown:
        print(f"unknown IDE: {', '.join(unknown)} (known: {', '.join(IDES)})")
        return 2
    names = argv or [n for n, user in IDES.items() if user.parent.is_dir()]
    if not names:
        print(f"no IDE config folder found (looked for: {', '.join(IDES)})")
        return 1
    for name in names:
        install(name, IDES[name])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
