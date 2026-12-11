# IDE setup (Linux)

One set of shortcuts and settings for the VS Code family: Cursor, Antigravity IDE and VS Code.

## Restore

```bash
python3 ~/workflow-helper/ubuntu/ide/install.py                # every IDE found: cursor, antigravity, code
python3 ~/workflow-helper/ubuntu/ide/install.py code           # one IDE
```

The script copies [`keybindings.json`](keybindings.json) into the IDE and merges [`settings.json`](settings.json) into the IDE's `settings.json`. It saves a `.bak-<time>` copy of each file it changes. If the IDE's `settings.json` has comments, the script does not change it. It prints the keys to merge by hand.

Install extensions from [`extensions.txt`](extensions.txt). Set `IDE` to the IDE's command: `cursor`, `antigravity-ide` or `code`.

```bash
IDE=code
grep -v '^#' ~/workflow-helper/ubuntu/ide/extensions.txt | while read -r ext; do
  "$IDE" --install-extension "$ext"
done
```

The list is a snapshot of Cursor's extensions. The `anysphere.*` entries ship with Cursor, so other IDEs fail to install them.

`commandsToSkipShell` must include `toggleSidebarVisibility` (Ctrl+B), `toggleAuxiliaryBar` (Ctrl+Shift+I), `collapseExplorerFolders` (Ctrl+Shift+Q), `newWindow` (Ctrl+Shift+N), and `zoomIn`, `zoomOut`, `zoomReset` (Ctrl+=, Ctrl+-, Ctrl+0). When the terminal has focus, the IDE sends a key to the shell unless the key's command is on this list or on the IDE's built-in list. The built-in list has none of these commands, so without them Claude Code or bash gets the key and the IDE does nothing.

Also set `vim.handleKeys` `"<C-`>"` and `"<C-b>"` to `false`. Leave `<C-i>` to Vim: it jumps forward, the pair of Ctrl+O. See [`vim_vsc.json`](../../vim_vsc.json).

## Keys

| Key | Action |
|---|---|
| Ctrl+Shift+I | chat panel (toggle; also works in terminal) |
| Ctrl+O / Ctrl+I | Vim jump back / forward (after `gd`; needs the Vim extension) |
| Ctrl+L | chat (focus / add; Cursor's own key) |
| Ctrl+B | explorer / left sidebar (toggle; also works in terminal) |
| Ctrl+Shift+Q | collapse explorer folders (also works in terminal) |
| Ctrl+Shift+N | new window (also works in terminal) |
| Ctrl+Alt+S | agent sidebar (toggle; Cursor only) |
| Ctrl+Shift+Alt+O | Outline: reveal and select the symbol under the cursor |
| Ctrl+1 | editor 1 |
| Ctrl+2 | editor 2 |
| Ctrl+3 | terminal (focus) |
| Ctrl+` | terminal (toggle; close returns to the editor that had focus) |

Ctrl+L and Ctrl+Alt+S run Cursor commands. Antigravity IDE and VS Code keep their own default for these two keys.

## PDF viewer (LaTeX Workshop)

Run again after each LaTeX Workshop update, then reload the window. It slows Ctrl+wheel zoom and makes Ctrl+0 fit the page. A resize (such as toggling the terminal) keeps the current zoom: the page fits once, on open and on Ctrl+0, and does not re-fit. Tested on 10.20.1. To undo, reinstall the extension.

```bash
sed -i -E -e 's/^ {8}const PIXELS_PER_LINE_SCALE = 30;/        const PIXELS_PER_LINE_SCALE = 120;/' \
  -e '/^  zoomReset\(\) \{/,/^  \}/ s/currentScaleValue = .*;/currentScaleValue = "page-fit";/' \
  -e '/^function onResize\(\) \{/,/^\}/ s/ \|\| currentScaleValue === "page-fit"//' \
  ~/.cursor/extensions/james-yu.latex-workshop-*/viewer/viewer.mjs
```

The path is Cursor's. For Antigravity IDE use `~/.antigravity-ide/extensions/`, and for VS Code use `~/.vscode/extensions/`.

If some wheel notches do nothing, use 53 instead of 120.

## Allowlist

See [`allowlist.txt`](allowlist.txt).
