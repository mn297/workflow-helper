#!/usr/bin/env python3
"""Copy this machine's Claude Code setup into the repo, or rebuild it from the repo on another machine.

`capture` writes the live setup into ubuntu/claude/: settings.json with the home folder as `$HOME`,
keybindings.json, the hook, status line and command files, and setup.json with the plugin
marketplaces, MCP servers, third-party skills and mode files. It moves skills that exist only on
this machine into skills/ and links them back. It refuses to write anything that holds an email address or a secret.

`install` links the files into ~/.claude, adds the marketplaces, installs plugins, skills and MCP
servers, and writes settings.json last, so the enabled and disabled plugins match the repo exactly.
Settings keys the repo does not name stay as they are. `--dry-run` prints the steps and changes nothing.

Not synced: login, chat history, project memory, account-synced skills (~/.claude/skills/synced), and
plugin marketplaces that live in a local folder.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

HOME = Path.home()
CLAUDE = HOME / ".claude"
AGENT_SKILLS = HOME / ".agents" / "skills"
SRC = Path(__file__).resolve().parent  # ubuntu/claude in the repo
REPO_SKILLS = SRC.parent.parent / "skills"
UV_TOOLS = HOME / ".local" / "share" / "uv" / "tools"

LINKED_FILES = ("CLAUDE.md", "keybindings.json", "statusline-command.sh", "subagent-statusline-command.sh")
LINKED_DIRS = ("hooks", "commands", "agents")
NOT_ADOPTED = {"synced"}  # Claude Code fills this folder from the claude.ai account.
SECRET_KEY = re.compile(r"api[_-]?key|token|secret|password|authorization|bearer|credential", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
ALLOWED_EMAIL = "users.noreply.github.com"


class Refused(Exception):
    """A captured value would put an email address or a secret into the repo."""


def to_portable(obj: Any) -> Any:
    """Replace this machine's home folder with the literal `$HOME` in every string."""
    if isinstance(obj, dict):
        return {k: to_portable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_portable(v) for v in obj]
    return obj.replace(str(HOME), "$HOME") if isinstance(obj, str) else obj


def to_local(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: to_local(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_local(v) for v in obj]
    return obj.replace("$HOME", str(HOME)) if isinstance(obj, str) else obj


def check_text(text: str, where: str) -> None:
    for match in EMAIL.finditer(text):
        if not match.group().endswith(ALLOWED_EMAIL):
            raise Refused(f"{where} holds an email address; remove it, then capture again")


def check_json(obj, where: str) -> None:
    """Refuse a non-empty string under a key that names a secret, and any email address."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if SECRET_KEY.search(key) and isinstance(value, str) and value:
                raise Refused(f"{where}.{key} looks like a secret; move it out of the file, then capture again")
            check_json(value, f"{where}.{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            check_json(value, f"{where}[{i}]")
    elif isinstance(obj, str):
        check_text(obj, where)


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def dump(obj) -> str:
    return json.dumps(obj, indent=2) + "\n"


def uv_tool_of(command: str) -> str | None:
    """Name the `uv tool` package that provides a command, if it lives under ~/.local/share/uv/tools."""
    found = shutil.which(command) if "/" not in command else command
    if not found:
        return None
    parts = Path(found).resolve().parts
    root = UV_TOOLS.resolve().parts
    return parts[len(root)] if parts[:len(root)] == root and len(parts) > len(root) else None


def plan_capture() -> tuple[dict[Path, str], list[tuple[str, Path]], list[str]]:
    """Work out every file to write, every skill folder to adopt, and the notes to print; write nothing."""
    writes: dict[Path, str] = {}
    adopt: list[tuple[str, Path]] = []
    notes: list[str] = []

    known = read_json(CLAUDE / "plugins" / "known_marketplaces.json", {})
    local_markets = {name for name, m in known.items() if m.get("source", {}).get("source") != "github"}
    marketplaces = {name: m["source"]["repo"] for name, m in sorted(known.items()) if name not in local_markets}
    for name in sorted(local_markets):
        notes.append(f"skipped marketplace {name}: it lives in a local folder")

    settings = read_json(CLAUDE / "settings.json", {})
    for key in ("extraKnownMarketplaces",):
        settings[key] = {k: v for k, v in settings.get(key, {}).items() if k not in local_markets}
    for key in ("enabledPlugins", "pluginConfigs"):
        if key in settings:
            settings[key] = {k: v for k, v in settings[key].items() if k.rpartition("@")[2] not in local_markets}
    settings = to_portable(settings)
    check_json(settings, "settings.json")
    writes[SRC / "settings.json"] = dump(settings)

    lock = read_json(HOME / ".agents" / ".skill-lock.json", {}).get("skills", {})
    npx_skills: dict[str, str] = {}
    skills_dir = CLAUDE / "skills"
    for entry in sorted(skills_dir.iterdir()) if skills_dir.is_dir() else ():
        if entry.name in NOT_ADOPTED or entry.name.startswith("."):
            continue
        target = entry.resolve()
        if target.is_relative_to(REPO_SKILLS.resolve()):
            continue
        source = lock.get(entry.name, {}).get("source")
        if entry.is_symlink() and source:
            npx_skills[entry.name] = source
        elif (REPO_SKILLS / entry.name).exists():
            notes.append(f"skipped skill {entry.name}: skills/{entry.name} already exists in the repo")
        else:
            for f in target.rglob("*"):
                if f.is_file() and f.suffix in (".md", ".py", ".sh", ".json", ".txt", ".yaml", ".toml"):
                    check_text(f.read_text(errors="replace"), f"skill {entry.name}/{f.relative_to(target)}")
            adopt.append((entry.name, target))

    servers = {}
    for name, config in sorted(read_json(HOME / ".claude.json", {}).get("mcpServers", {}).items()):
        try:
            check_json(config, f"mcpServers.{name}")
        except Refused:
            notes.append(f"skipped MCP server {name}: it holds a key or token (ubuntu/setup-llm.sh wires context7)")
            continue
        server = {"config": dict(config)}
        if tool := uv_tool_of(config.get("command", "")):
            server["uv_tool"] = tool
            if "/" in config["command"]:
                server["config"]["command"] = str(HOME / ".local" / "bin" / Path(config["command"]).name)
        servers[name] = to_portable(server)

    setup = {
        "marketplaces": marketplaces,
        "npx_skills": npx_skills,
        "mcp_servers": servers,
        "mode_files": {p.name: p.read_text() for p in sorted(CLAUDE.glob(".*-active"))},
    }
    check_json(setup, "setup.json")
    writes[SRC / "setup.json"] = dump(setup)

    for name in LINKED_FILES:
        live = CLAUDE / name
        if live.is_file() and not live.is_symlink():
            writes[SRC / name] = live.read_text()
    for folder in LINKED_DIRS:
        for live in sorted((CLAUDE / folder).glob("*")) if (CLAUDE / folder).is_dir() else ():
            if live.is_file() and not live.is_symlink():
                writes[SRC / folder / live.name] = live.read_text()
    for path, text in writes.items():
        check_text(text, str(path.relative_to(SRC)))
        if path.suffix != ".json" and str(HOME) in text:
            notes.append(f"{path.relative_to(SRC)} names {HOME}; write $HOME there so it works on other machines")
    return writes, adopt, notes


def capture(dry_run: bool) -> int:
    try:
        writes, adopt, notes = plan_capture()
    except Refused as error:
        print(f"sync: {error}", file=sys.stderr)
        return 2
    if dry_run:
        for path, text in writes.items():
            old = path.read_text() if path.exists() else None
            print(f"{'same' if old == text else 'write'} {path.relative_to(SRC.parent.parent)}")
        for name, folder in adopt:
            print(f"move {folder} into skills/{name}")
        print(*notes, sep="\n")
        return 0
    for path, text in writes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        print(f"wrote {path.relative_to(SRC.parent.parent)}")
    for name, folder in adopt:
        # Copy first, then remove the original, so a failed copy loses nothing.
        shutil.copytree(folder, REPO_SKILLS / name, symlinks=True)
        for place in (CLAUDE / "skills" / name, AGENT_SKILLS / name, folder):
            if place.is_symlink():
                place.unlink()
            elif place.is_dir():
                shutil.rmtree(place)
        print(f"moved skill {name} into skills/{name}")
    if adopt:
        subprocess.run(["bash", str(REPO_SKILLS / "install.sh")], check=True)
    for note in notes:
        print(note)
    return 0


def merge(live: dict, wanted: dict) -> dict:
    """Lay the repo settings over the live ones, one level deep, so machine-local plugins and marketplaces stay."""
    merged = dict(live)
    for key, value in wanted.items():
        both_dicts = isinstance(value, dict) and isinstance(live.get(key), dict)
        merged[key] = {**live[key], **value} if both_dicts else value
    return merged


class Runner:
    """Run install steps, or print them under --dry-run, and remember which ones failed."""

    def __init__(self, dry_run: bool):
        self.dry_run = dry_run
        self.failed: list[str] = []

    def run(self, *argv: str) -> None:
        print("$ " + " ".join(argv))
        if self.dry_run:
            return
        if not shutil.which(argv[0]):
            self.failed.append(f"{argv[0]} not found: {' '.join(argv)}")
            return
        if subprocess.run(argv).returncode != 0:
            self.failed.append(" ".join(argv))

    def link(self, target: Path, link: Path) -> None:
        if link.is_symlink() and link.resolve() == target.resolve():
            return
        print(f"link {link} -> {target}")
        if self.dry_run:
            return
        link.parent.mkdir(parents=True, exist_ok=True)
        if link.is_symlink() or (link.is_file() and link.read_bytes() == target.read_bytes()):
            link.unlink()
        elif link.exists():
            backup = link.with_name(link.name + ".bak")
            link.rename(backup)
            print(f"  kept the old file as {backup}")
        link.symlink_to(target)

    def write(self, path: Path, text: str) -> None:
        if path.exists() and path.read_text() == text:
            return
        print(f"write {path}")
        if not self.dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)


def install(dry_run: bool) -> int:
    setup = to_local(read_json(SRC / "setup.json", None) or {})
    wanted = to_local(read_json(SRC / "settings.json", None) or {})
    if not setup or not wanted:
        print("sync: ubuntu/claude has no setup.json or settings.json; run capture on the source machine first",
              file=sys.stderr)
        return 2
    r = Runner(dry_run)

    for name in LINKED_FILES:
        if (SRC / name).exists():
            r.link(SRC / name, CLAUDE / name)
    for folder in LINKED_DIRS:
        for f in sorted((SRC / folder).glob("*")) if (SRC / folder).is_dir() else ():
            r.link(f, CLAUDE / folder / f.name)

    r.run("bash", str(REPO_SKILLS / "install.sh"), "-y")
    for name, source in setup.get("npx_skills", {}).items():
        if not (CLAUDE / "skills" / name).exists():
            r.run("npx", "-y", "skills", "add", source, "-g", "-y", "--skill", name, "--agent", "claude-code")

    known = read_json(CLAUDE / "plugins" / "known_marketplaces.json", {})
    for name, repo in setup.get("marketplaces", {}).items():
        if name not in known:
            r.run("claude", "plugin", "marketplace", "add", repo)
    installed = read_json(CLAUDE / "plugins" / "installed_plugins.json", {}).get("plugins", {})
    for plugin in wanted.get("enabledPlugins", {}):
        if plugin not in installed:
            r.run("claude", "plugin", "install", plugin)

    servers = read_json(HOME / ".claude.json", {}).get("mcpServers", {})
    for name, server in setup.get("mcp_servers", {}).items():
        if name in servers:
            continue
        command = server["config"].get("command", "")
        missing = not (Path(command).exists() if "/" in command else shutil.which(command))
        if server.get("uv_tool") and missing:
            r.run("uv", "tool", "install", server["uv_tool"])
        r.run("claude", "mcp", "add-json", "-s", "user", name, json.dumps(server["config"]))

    for name, text in setup.get("mode_files", {}).items():
        r.write(CLAUDE / name, text)
    # Last, because `claude plugin install` rewrites settings.json and enables what it installs.
    live = read_json(CLAUDE / "settings.json", {})
    if (merged := merge(live, wanted)) != live:
        r.write(CLAUDE / "settings.json", dump(merged))

    if r.failed:
        print(f"\n{len(r.failed)} step(s) failed:", *r.failed, sep="\n  ")
        return 1
    print("\nDone. Restart Claude Code to load the plugins and settings." if not dry_run else "\nDry run: nothing changed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    cap = commands.add_parser("capture", help="copy this machine's Claude setup into the repo")
    cap.add_argument("--dry-run", action="store_true", help="print what would change and change nothing")
    inst = commands.add_parser("install", help="rebuild the Claude setup from the repo")
    inst.add_argument("--dry-run", action="store_true", help="print the steps and change nothing")
    args = parser.parse_args()
    return capture(args.dry_run) if args.command == "capture" else install(args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
