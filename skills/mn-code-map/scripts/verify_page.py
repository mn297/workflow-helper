#!/usr/bin/env python3
"""Check that every file path, path:line and code symbol on a code map page still resolves in the code.

Reads an .html or .md page and reports, per claim:

- MISSING   a cited file that exists nowhere under the root;
- AMBIGUOUS a bare file name that matches more than one file (each candidate is checked);
- PAST END  a path:line past the end of the file;
- NO SYMBOL a path:line whose lines (with a margin) hold none of the code symbols of the same
            table row, list item or paragraph, and that sits inside no function or class
            of those names: the line numbers have probably drifted;
- NOT FOUND a code symbol (in <code> or backticks) that no source file mentions.

``--stale`` lists the cited files that changed since the commit the page pins in
``<meta name="code-map-commit" content="...">`` (or ``--commit``), and those with
uncommitted changes. Exit status 1 if any MISSING, PAST END or NOT FOUND remains.

    python3 verify_page.py <page> [--root <project-dir>] [--stale] [--commit <hash>] [--margin 3]

Stdlib only. The root defaults to the folder above the page's ``docs/``.
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

SOURCE_EXT = {".py", ".sh", ".toml", ".yaml", ".yml", ".js", ".ts", ".cpp", ".cc", ".h", ".hpp", ".rs", ".go"}
FILE_EXT = "py|md|toml|json|yaml|yml|sh|html|js|ts|txt|log|npz|rrd|png|cpp|cc|h|hpp|rs|go|ipynb|csv"
OUTPUT_EXT = {".json", ".npz", ".rrd", ".png", ".csv", ".txt", ".log"}
PATH_RE = re.compile(
    rf"(?<![\w/.-])((?:[\w.-]+/)*[\w-][\w.-]*\.(?:{FILE_EXT}))\b(?::(\d+)(?:-(\d+))?((?:(?:,\s*|\s+and\s+)\d+(?:-\d+)?)*))?"
)
EXTRA_LINES_RE = re.compile(r"(\d+)(?:-(\d+))?")
SYMBOL_RE = re.compile(r"^[A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*(?:\(\))?$")
URL_RE = re.compile(r"https?://\S+")
CALL_RE = re.compile(r"^(?:[\w\s,]+=\s*)?([A-Za-z_][\w.]*)\(")
HASH_RE = re.compile(r"^[0-9a-f]{7,40}$")
BLOCK_TAGS = {"tr", "li", "p", "pre", "dd", "dt", "h1", "h2", "h3", "h4", "figcaption", "td", "th"}
ROW_TAGS = {"tr", "li", "p", "pre", "dd", "dt", "h1", "h2", "h3", "h4", "figcaption"}


class Blocks(HTMLParser):
    """Split an HTML page into blocks (a table row, a list item, a paragraph) of text and code spans."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks: list[dict] = []
        self.stack: list[dict] = []
        self.skip = 0
        self.code = 0
        self.code_buf = ""
        self.meta: dict[str, str] = {}

    def _gap(self):
        if self.stack:
            self.stack[-1]["text"] += " "

    def handle_starttag(self, tag, attrs):
        self._gap()
        a = dict(attrs)
        if tag == "meta" and a.get("name"):
            self.meta[a["name"]] = a.get("content", "")
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ROW_TAGS:
            self.stack.append({"text": "", "code": []})
        elif tag == "code":
            self.code += 1
            self.code_buf = ""

    def handle_endtag(self, tag):
        self._gap()
        if tag in ("script", "style"):
            self.skip -= 1
        elif tag in ROW_TAGS and self.stack:
            b = self.stack.pop()
            if self.stack:  # a nested block also counts for its parent row
                self.stack[-1]["text"] += " " + b["text"]
                self.stack[-1]["code"] += b["code"]
            self.blocks.append(b)
        elif tag == "code" and self.code:
            self.code -= 1
            if self.stack:
                self.stack[-1]["code"].append(self.code_buf.strip())
            else:
                self.blocks.append({"text": self.code_buf, "code": [self.code_buf.strip()]})

    def handle_data(self, data):
        if self.skip:
            return
        if self.code:
            self.code_buf += data
        if self.stack:
            self.stack[-1]["text"] += data
        elif data.strip():
            self.blocks.append({"text": data, "code": []})


def md_blocks(text: str) -> list[dict]:
    out, in_fence = [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        code = [] if in_fence else re.findall(r"`([^`]+)`", line)
        out.append({"text": line, "code": code if not in_fence else [line.strip()]})
    return out


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True).stdout


def tracked(root: Path) -> list[Path]:
    out = git(root, "ls-files", "-z", "--", ".")
    files = [Path(p) for p in out.split("\0") if p]
    if not files:  # not a git repo: walk
        files = [p.relative_to(root) for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    return files


def default_root(page: Path) -> Path:
    for d in page.resolve().parents:
        if d.name == "docs":
            return d.parent
    top = git(page.parent, "rev-parse", "--show-toplevel").strip()
    return Path(top) if top else page.parent


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("page", type=Path)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--stale", action="store_true", help="list cited files changed since the pinned commit")
    ap.add_argument("--commit", default=None, help="the commit the page describes (default: its meta tag)")
    ap.add_argument("--margin", type=int, default=3, help="lines around a path:line to look for its symbols")
    args = ap.parse_args()
    page = args.page.resolve()
    root = (args.root or default_root(page)).resolve()

    raw = page.read_text(errors="replace")
    if page.suffix in (".html", ".htm"):
        p = Blocks()
        p.feed(raw)
        blocks, meta = p.blocks, p.meta
        # keep only the innermost copy of nested text for symbols: rows carry their cells
        blocks = [b for b in blocks if b["text"].strip() or b["code"]]
    else:
        blocks, meta = md_blocks(raw), {}
    commit = args.commit or meta.get("code-map-commit")

    files = tracked(root)
    by_name: dict[str, list[Path]] = {}
    for f in files:
        by_name.setdefault(f.name, []).append(f)
    source_words: set[str] = set()
    lines_of: dict[Path, list[str]] = {}
    for f in files:
        if f.suffix in SOURCE_EXT and (root / f).is_file():
            text = (root / f).read_text(errors="replace")
            lines_of[f] = text.splitlines()
            source_words.update(re.findall(r"[A-Za-z_]\w*", text))

    top = git(root, "rev-parse", "--show-toplevel").strip()
    top = Path(top) if top else root
    repo_by_name: dict[str, list[Path]] = {}

    def resolve(ref: str) -> list[Path]:
        """Paths relative to the root; a path found only elsewhere in the repo comes back absolute."""
        p = Path(ref)
        if (root / p).is_file():
            return [p]
        cands = [f for f in by_name.get(p.name, []) if f.as_posix().endswith(ref)]
        if cands:
            return cands
        if (root / p).exists():
            return [p]
        if (top / p).is_file():
            return [top / p]
        if not repo_by_name and top != root:
            for f in tracked(top):
                repo_by_name.setdefault(f.name, []).append(top / f)
        return [f for f in repo_by_name.get(p.name, []) if f.as_posix().endswith(ref)]

    def file_lines(f: Path) -> list[str]:
        if f not in lines_of:
            lines_of[f] = (root / f).read_text(errors="replace").splitlines()  # root / abs = abs
        return lines_of[f]

    spans_of: dict[Path, dict[str, list[tuple[int, int]]]] = {}

    def def_spans(f: Path) -> dict[str, list[tuple[int, int]]]:
        """The line spans of every function and class of a Python file, by name."""
        if f not in spans_of:
            spans: dict[str, list[tuple[int, int]]] = {}
            if f.suffix == ".py":
                try:
                    tree = ast.parse("\n".join(file_lines(f)))
                except SyntaxError:
                    tree = None
                for node in ast.walk(tree) if tree else []:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        spans.setdefault(node.name, []).append((node.lineno, node.end_lineno))
            spans_of[f] = spans
        return spans_of[f]

    problems = {"MISSING": [], "AMBIGUOUS": [], "PAST END": [], "NO SYMBOL": [], "NOT FOUND": []}
    outputs, cited, n_paths, n_lines, n_syms, n_named = set(), set(), 0, 0, 0, 0
    seen_paths, seen_syms = set(), set()
    ambiguous: dict[str, list[Path]] = {}
    pending_syms: list[str] = []
    for b in blocks:
        text = URL_RE.sub(" ", b["text"])
        syms = []
        for c in b["code"]:
            c = c.strip()
            call = CALL_RE.match(c)  # "fit.theta_of(prior, G, psi)" names fit.theta_of
            c = call.group(1) if call and not SYMBOL_RE.match(c) else c
            if (
                SYMBOL_RE.match(c)
                and len(c) >= 3
                and not PATH_RE.fullmatch(c)
                and not HASH_RE.match(c)
                and Path(c).suffix.lstrip(".") not in FILE_EXT.split("|")
            ):
                syms.append(c.removesuffix("()"))
        for m in PATH_RE.finditer(text):
            # The symbols of the same row, list item or paragraph: a cited line must hold one,
            # or sit inside the body of a function or class of that name.
            row_words = {part for s in syms for part in s.split(".") if len(part) >= 3}
            ref, a, z, extra = m.group(1), m.group(2), m.group(3), m.group(4)
            ranges = []
            if a:
                ranges.append((int(a), int(z or a)))
                for e in EXTRA_LINES_RE.finditer(extra or ""):
                    ranges.append((int(e.group(1)), int(e.group(2) or e.group(1))))
            key = (ref, tuple(ranges), frozenset(row_words), m.start(), id(b))
            if key in seen_paths:
                continue
            seen_paths.add(key)
            n_paths += 1
            cands = resolve(ref)
            if not cands:
                if "/" not in ref and Path(ref).suffix in OUTPUT_EXT:
                    outputs.add(ref)  # a file a run writes, not a path into the code
                else:
                    problems["MISSING"].append(f"{m.group(0)}   in: {text.strip()[:90]}")
                continue
            if len(cands) > 1 and not ranges:
                ambiguous.setdefault(ref, cands)
            cited.update(cands)
            for lo, hi in ranges:
                n_lines += 1
                verdicts = []
                for f in cands:
                    if f.suffix not in SOURCE_EXT and f.suffix not in (".md", ".html"):
                        continue
                    L = file_lines(f)
                    if hi > len(L):
                        verdicts.append(("PAST END", f"{f.as_posix()}:{lo}-{hi} (file has {len(L)} lines)"))
                        continue
                    if row_words:
                        n_named += 1
                        window = "\n".join(L[max(0, lo - 1 - args.margin) : hi + args.margin])
                        spans = def_spans(f)
                        inside = any(a0 <= lo and hi <= z0 for w in row_words for a0, z0 in spans.get(w, []))
                        if not inside and not any(re.search(rf"\b{re.escape(w)}\b", window) for w in row_words):
                            names = ", ".join(sorted(row_words)[:5])
                            verdicts.append(("NO SYMBOL", f"{f.as_posix()}:{lo}-{hi} holds none of {names}"))
                            continue
                    verdicts.append(("OK", ""))
                if verdicts and not any(v == "OK" for v, _ in verdicts):
                    kind = "PAST END" if all(v == "PAST END" for v, _ in verdicts) else "NO SYMBOL"
                    problems[kind].append("; ".join(msg for _, msg in verdicts))
        pending_syms += [s for s in syms if s not in seen_syms]
        seen_syms.update(syms)

    for f in cited:
        if f.is_absolute() and f.suffix in SOURCE_EXT:  # a cited file outside the root
            source_words.update(re.findall(r"[A-Za-z_]\w*", "\n".join(file_lines(f))))
    for s in pending_syms:
        n_syms += 1
        missing = [part for part in s.split(".") if part not in source_words]
        if missing:
            problems["NOT FOUND"].append(f"{s}  (no source file mentions {', '.join(missing)})")

    problems["AMBIGUOUS"] = [f"{r} -> " + ", ".join(c.as_posix() for c in cs) for r, cs in ambiguous.items()]
    print(f"page:   {page}")
    print(f"root:   {root}  ({len(files)} tracked files)")
    print(f"commit: {commit or 'none pinned: add <meta name=\"code-map-commit\" content=\"<hash>\">'}")
    print(
        f"checked {n_paths} path refs, {n_lines} line refs ({n_named} in a row that names code symbols), "
        f"{n_syms} code symbols"
    )
    titles = {"NO SYMBOL": "NO SYMBOL (a warning: look at each line by eye)"}
    for kind, items in problems.items():
        print(f"\n{titles.get(kind, kind)}: {len(items)}")
        for it in items:
            print(f"  {it}")
    if outputs:
        print(f"\noutput names, not checked: {', '.join(sorted(outputs))}")

    if args.stale:
        print()
        if not commit:
            print("stale: no commit pinned, pass --commit")
        else:
            names = [c.as_posix() for c in sorted(cited)]
            changed = git(root, "diff", "--name-only", f"{commit}", "HEAD", "--relative", "--", *names).split()
            dirty = [ln[3:] for ln in git(root, "status", "--porcelain", "--", *names).splitlines()]
            print(f"stale: {len(changed)} cited files changed since {commit}, {len(dirty)} with uncommitted changes")
            for c in changed:
                print(f"  changed  {c}")
            for c in dirty:
                print(f"  dirty    {c}")
    bad = problems["MISSING"] or problems["PAST END"] or problems["NOT FOUND"]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
