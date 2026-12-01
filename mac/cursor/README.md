# Cursor (macOS)

## Restore

```bash
mkdir -p ~/Library/Application\ Support/Cursor/User
cp ~/workflow-helper/mac/cursor/keybindings.json ~/Library/Application\ Support/Cursor/User/keybindings.json
```

Merge [`settings.json`](settings.json) into `~/Library/Application Support/Cursor/User/settings.json`.

`commandsToSkipShell` must include `toggleSidebarVisibility` (Cmd+B), `toggleAgents` (Cmd+I), and `collapseExplorerFolders` (Ctrl+Shift+Q). Claude Code turns on the Kitty keyboard protocol, which sends Cmd and Ctrl+Shift keys to the terminal app. If the commands are missing, Claude Code eats those keys. Cmd+B and Cmd+I still work in plain zsh without this.

## Keys

| Key | Action |
|---|---|
| Ctrl+Cmd+1 / Ctrl+Cmd+E / Cmd+K Cmd+E | editor 1 |
| Ctrl+Cmd+2 | editor 2 |
| Ctrl+Cmd+3 / Ctrl+Cmd+` | terminal (focus) |
| Ctrl+` | terminal (toggle panel) |
| Opt+Cmd+Up / Down | previous / next terminal group |
| Opt+Cmd+Left / Right | previous / next split pane |
| Cmd+\ | split terminal (when focused) |
| Opt+Cmd+Backspace | kill terminal (when focused) |
| Opt+Left / Right | word-wise movement in the shell |
| Cmd+I | chat panel (toggle; also works in terminal) |
| Cmd+L | chat (focus / add) |
| Ctrl+Cmd+L | add files to composer |
| Cmd+B | explorer / left sidebar (toggle; also works in terminal) |
| Ctrl+Shift+Q | collapse explorer folders (also works in terminal) |
