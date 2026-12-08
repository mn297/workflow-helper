# Cursor (Linux)

These files also serve Antigravity and VS Code.

## Restore

```bash
python3 ~/workflow-helper/ubuntu/cursor/install.py                # every IDE found: cursor, antigravity, code
python3 ~/workflow-helper/ubuntu/cursor/install.py antigravity    # one IDE
```

The script copies [`keybindings.json`](keybindings.json) into the IDE and merges [`settings.json`](settings.json) into the IDE's `settings.json`. It saves a `.bak-<time>` copy of each file it changes. If the IDE's `settings.json` has comments, the script does not change it. It prints the keys to merge by hand.

Install extensions from [`extensions.txt`](extensions.txt):

```bash
grep -v '^#' ~/workflow-helper/ubuntu/cursor/extensions.txt | while read -r ext; do
  cursor --install-extension "$ext"
done
```

`commandsToSkipShell` must include `toggleSidebarVisibility` (Ctrl+B), `toggleAuxiliaryBar` (Ctrl+Shift+I), `collapseExplorerFolders` (Ctrl+Shift+Q), `newWindow` (Ctrl+Shift+N), and `zoomIn`, `zoomOut`, `zoomReset` (Ctrl+=, Ctrl+-, Ctrl+0). When the terminal has focus, Cursor sends a key to the shell unless the key's command is on this list or on Cursor's built-in list. The built-in list has none of these commands, so without them Claude Code or bash gets the key and Cursor does nothing.

Also set `vim.handleKeys` `"<C-`>"` and `"<C-b>"` to `false`. Leave `<C-i>` to Vim: it jumps forward, the pair of Ctrl+O. See [`vim_vsc.json`](../../vim_vsc.json).

## Keys

| Key | Action |
|---|---|
| Ctrl+Shift+I | chat panel (toggle; also works in terminal) |
| Ctrl+O / Ctrl+I | Vim jump back / forward (after `gd`) |
| Ctrl+L | chat (focus / add) |
| Ctrl+B | explorer / left sidebar (toggle; also works in terminal) |
| Ctrl+Shift+Q | collapse explorer folders (also works in terminal) |
| Ctrl+Shift+N | new window (also works in terminal) |
| Ctrl+Alt+S | agent sidebar (toggle) |
| Ctrl+1 | editor 1 |
| Ctrl+2 | editor 2 |
| Ctrl+3 | terminal (focus) |
| Ctrl+` | terminal (toggle; close returns to the editor that had focus) |

## PDF viewer (LaTeX Workshop)

Run again after each LaTeX Workshop update, then reload the window. It slows Ctrl+wheel zoom and makes Ctrl+0 fit the page. A resize (such as toggling the terminal) keeps the current zoom: the page fits once, on open and on Ctrl+0, and does not re-fit. Tested on 10.20.1. To undo, reinstall the extension.

```bash
sed -i -E -e 's/^ {8}const PIXELS_PER_LINE_SCALE = 30;/        const PIXELS_PER_LINE_SCALE = 120;/' \
  -e '/^  zoomReset\(\) \{/,/^  \}/ s/currentScaleValue = .*;/currentScaleValue = "page-fit";/' \
  -e '/^function onResize\(\) \{/,/^\}/ s/ \|\| currentScaleValue === "page-fit"//' \
  ~/.cursor/extensions/james-yu.latex-workshop-*/viewer/viewer.mjs
```

If some wheel notches do nothing, use 53 instead of 120.

## Allowlist

See [`allowlist.txt`](allowlist.txt).
