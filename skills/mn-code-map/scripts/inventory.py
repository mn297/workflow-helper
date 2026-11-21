#!/usr/bin/env python3
"""List every tracked source file of a project as a markdown table, with its importers and entry points.

For each file: its line count, how many other files of the project import it
(Python only, from the AST), the first line of its module docstring, and its
top-level classes and functions. A file is an entry point if it has a
``__main__`` guard, is a ``__main__.py``, or no other file imports it. Files
come from ``git ls-files`` when the project is in a git repo, else from a walk.

    python3 inventory.py <project-dir> [--ext .py,.sh,.toml] [--exclude tests/,docs/] [--json]

Stdlib only. Run it with any python3; it does not import the project.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_EXT = ".py,.sh,.toml,.yaml,.yml,.js,.ts,.cpp,.cc,.h,.hpp,.rs,.go"


def list_files(root: Path, exts: set[str], exclude: list[str]) -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z", "--", "."],
            cwd=root,
            capture_output=True,
            check=True,
        ).stdout.decode()
        rel = [Path(p) for p in out.split("\0") if p]
    except (subprocess.CalledProcessError, FileNotFoundError):
        rel = [
            Path(dp, f).relative_to(root)
            for dp, dn, fn in os.walk(root)
            if not any(part.startswith(".") for part in Path(dp).relative_to(root).parts)
            for f in fn
        ]
    keep = []
    for p in rel:
        s = p.as_posix()
        if p.suffix in exts and not any(s.startswith(e) or f"/{e}" in f"/{s}" for e in exclude):
            if (root / p).is_file():
                keep.append(p)
    return sorted(keep)


def module_names(p: Path) -> list[str]:
    """Every dotted suffix of the path, so 'ntree/twin/fit.py' answers to 'ntree.twin.fit', 'twin.fit', 'fit'."""
    parts = list(p.with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return [".".join(parts[i:]) for i in range(len(parts)) if parts[i:]]


def package_of(p: Path) -> list[str]:
    parts = list(p.with_suffix("").parts)
    return parts[:-1]


def python_facts(path: Path, rel: Path) -> dict:
    src = path.read_text(errors="replace")
    facts = {"doc": "", "names": [], "imports": [], "main": rel.name == "__main__.py"}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        facts["doc"] = "(does not parse)"
        return facts
    doc = ast.get_docstring(tree)
    if doc:
        facts["doc"] = doc.strip().splitlines()[0]
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                facts["names"].append(node.name)
        elif isinstance(node, ast.If):
            t = node.test
            if (
                isinstance(t, ast.Compare)
                and isinstance(t.left, ast.Name)
                and t.left.id == "__name__"
            ):
                facts["main"] = True
    pkg = package_of(rel)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            facts["imports"] += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg[: len(pkg) - (node.level - 1)] if node.level > 1 else pkg
                mod = ".".join(base + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            facts["imports"].append(mod)
            facts["imports"] += [f"{mod}.{a.name}" if mod else a.name for a in node.names]
    return facts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path)
    ap.add_argument("--ext", default=DEFAULT_EXT, help="comma-separated suffixes")
    ap.add_argument("--exclude", default="", help="comma-separated path prefixes to skip")
    ap.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    args = ap.parse_args()
    root = args.root.resolve()
    exts = {e if e.startswith(".") else f".{e}" for e in args.ext.split(",") if e}
    exclude = [e for e in args.exclude.split(",") if e]
    files = list_files(root, exts, exclude)

    rows = []
    by_module: dict[str, Path] = {}
    for p in files:
        if p.suffix == ".py":
            for name in module_names(p):
                by_module.setdefault(name, p)  # the first, shortest path wins a clash
    for p in files:
        text = (root / p).read_text(errors="replace")
        row = {"path": p.as_posix(), "lines": text.count("\n") + (not text.endswith("\n") and bool(text))}
        if p.suffix == ".py":
            row.update(python_facts(root / p, p))
        rows.append(row)

    importers: dict[str, set[str]] = {r["path"]: set() for r in rows}
    for r in rows:
        for imp in r.get("imports", []):
            parts = imp.split(".")
            for i in range(len(parts), 0, -1):  # the longest prefix that names a file
                target = by_module.get(".".join(parts[:i]))
                if target is not None:
                    # Importing a.b.c also runs a/__init__.py and a/b/__init__.py.
                    hits = [target] + [d / "__init__.py" for d in target.parents]
                    for t in hits:
                        key = t.as_posix()
                        if key in importers and key != r["path"]:
                            importers[key].add(r["path"])
                    break
    for r in rows:
        r["imported_by"] = len(importers[r["path"]])
        is_py = r["path"].endswith(".py")
        name = Path(r["path"]).name
        # pytest runs the tests, and a package __init__ runs on any import below it.
        passive = name == "__init__.py" or name == "conftest.py" or name.startswith("test_")
        r["entry"] = bool(r.get("main")) or (is_py and r["imported_by"] == 0 and not passive)
        r.pop("imports", None)

    if args.json:
        json.dump(rows, sys.stdout, indent=1)
        print()
        return
    total = sum(r["lines"] for r in rows)
    print(f"# Inventory of {root.name}\n")
    print(f"{len(rows)} files, {total} lines. Imported by: how many other files of the project import it.")
    print("Entry: a `__main__` guard, a `__main__.py`, or a Python file nothing imports (not tests, not `__init__.py`).\n")
    print("| File | Lines | Imported by | Entry | First docstring line | Top-level names |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        names = ", ".join(r.get("names", [])[:8]) + (" ..." if len(r.get("names", [])) > 8 else "")
        doc = r.get("doc", "").replace("|", "\\|")
        print(
            f"| `{r['path']}` | {r['lines']} | {r['imported_by'] if r['path'].endswith('.py') else ''} "
            f"| {'yes' if r['entry'] else ''} | {doc} | {names} |"
        )
    modules = [r for r in rows if r["path"].endswith(".py") and not r["path"].endswith("__init__.py")]
    spine = sorted(modules, key=lambda r: -r["imported_by"])[:8]
    print("\nMost imported (the spine): " + ", ".join(f"`{r['path']}` ({r['imported_by']})" for r in spine))


if __name__ == "__main__":
    main()
