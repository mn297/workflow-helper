#!/bin/bash
# Make Ghostty the desktop terminal on Ubuntu 26.04, where it ships in universe.
#
# Ghostty supports Shift+Enter in Claude Code natively; Ptyxis and GNOME Terminal
# (VTE) cannot. This script:
#
#   1. Installs or updates the ghostty package.
#   2. Copies ghostty/config.ghostty (theme) to ~/.config/ghostty/.
#   3. Turns on the colored bash prompt for TERM=xterm-ghostty. Ubuntu's stock
#      ~/.bashrc colors it only for xterm-color and *-256color.
#   4. Writes a local copy of Ghostty's desktop entry that launches a separate
#      process. A single-instance launch drops --working-directory for a plain
#      shell, so Files' "Open in Terminal" opened in ~, not in the folder.
#      The dock still starts Ghostty through D-Bus, as one shared instance.
#   5. Puts Ghostty first in ~/.config/xdg-terminals.list, the default terminal
#      that Ctrl+Alt+T and "Open in Terminal" run through xdg-terminal-exec,
#      and clears xdg-terminal-exec's cache, which otherwise keeps the old one.
#   6. Points x-terminal-emulator at Ghostty and pins it to the dock.
#
# Usage:
#   ./ubuntu/setup_ghostty.sh       safe to run again; asks for sudo for apt and update-alternatives
#
# Undo: rm ~/.local/share/applications/com.mitchellh.ghostty.desktop, take
# com.mitchellh.ghostty.desktop out of ~/.config/xdg-terminals.list, and run
# rm ~/.cache/xdg-terminal-exec. ~/.bashrc and the config keep .bak-<time> copies.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
ID=com.mitchellh.ghostty.desktop
SYSTEM_ENTRY="/usr/share/applications/$ID"
LOCAL_ENTRY="$HOME/.local/share/applications/$ID"
CONFIG="$HOME/.config/ghostty/config.ghostty"
TERMINALS="$HOME/.config/xdg-terminals.list"

say() { printf '\n==> %s\n' "$*"; }

say "Installing or updating ghostty"
sudo apt update
sudo apt install -y ghostty
ghostty --version | head -1

say "Installing the config (theme)"
mkdir -p "$(dirname "$CONFIG")"
if [ -f "$CONFIG" ] && cmp -s "$HERE/ghostty/config.ghostty" "$CONFIG"; then
	echo "already current: $CONFIG"
else
	[ -s "$CONFIG" ] && cp -p "$CONFIG" "$CONFIG.bak-$STAMP"
	cp "$HERE/ghostty/config.ghostty" "$CONFIG"
	echo "installed $CONFIG"
fi

say "Coloring the bash prompt for xterm-ghostty"
# Matches the stock line (xterm-color|*-256color) color_prompt=yes;;) and its shfmt form.
PROMPT_LINE='^([[:space:]]*xterm-color[[:space:]]*\|[[:space:]]*\*-256color)(\)[[:space:]]*color_prompt=yes)'
if grep -q 'xterm-ghostty' "$HOME/.bashrc"; then
	echo "already in ~/.bashrc"
elif grep -Eq "$PROMPT_LINE" "$HOME/.bashrc"; then
	cp -p "$HOME/.bashrc" "$HOME/.bashrc.bak-$STAMP"
	sed -E -i "s/$PROMPT_LINE/\1 | xterm-ghostty\2/" "$HOME/.bashrc"
	grep -n 'xterm-ghostty' "$HOME/.bashrc"
else
	echo "no stock color_prompt case in ~/.bashrc; add xterm-ghostty to it by hand"
fi

say "Writing the desktop entry that opens Ghostty in the requested folder"
# Rebuilt from the package's entry on every run, so it follows package updates.
mkdir -p "$(dirname "$LOCAL_ENTRY")"
ENTRY="$(
	echo "# Written by workflow-helper/ubuntu/setup_ghostty.sh: a separate process per launch,"
	echo "# because a single-instance launch drops --working-directory for a plain shell."
	sed '0,/^Exec=.*/s//Exec=\/usr\/bin\/ghostty --gtk-single-instance=false/' "$SYSTEM_ENTRY"
)"
if [ -f "$LOCAL_ENTRY" ] && [ "$(cat "$LOCAL_ENTRY")" = "$ENTRY" ]; then
	echo "already current: $LOCAL_ENTRY"
else
	printf '%s\n' "$ENTRY" >"$LOCAL_ENTRY"
	update-desktop-database "$(dirname "$LOCAL_ENTRY")" 2>/dev/null || true
	echo "wrote $LOCAL_ENTRY"
fi

say "Making Ghostty the default terminal (Ctrl+Alt+T, Open in Terminal)"
if [ "$(head -1 "$TERMINALS" 2>/dev/null)" = "$ID" ]; then
	echo "already first in $TERMINALS"
else
	# Keep the old entries after Ghostty as fallbacks.
	OLD="$(grep -vx "$ID" "$TERMINALS" 2>/dev/null || true)"
	printf '%s\n' "$ID" $OLD >"$TERMINALS"
	echo "wrote $TERMINALS:"
	sed 's/^/  /' "$TERMINALS"
fi
rm -f "$HOME/.cache/xdg-terminal-exec"

say "Pointing x-terminal-emulator at Ghostty"
if ! update-alternatives --list x-terminal-emulator 2>/dev/null | grep -qx /usr/bin/ghostty; then
	sudo update-alternatives --install /usr/bin/x-terminal-emulator x-terminal-emulator /usr/bin/ghostty 50
fi
if [ "$(readlink -f /etc/alternatives/x-terminal-emulator)" = /usr/bin/ghostty ]; then
	echo "already set"
else
	sudo update-alternatives --set x-terminal-emulator /usr/bin/ghostty
fi

say "Checking Ctrl+Alt+T and pinning Ghostty to the dock"
if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ] && command -v gsettings >/dev/null; then
	# GNOME runs this for Ctrl+Alt+T; xdg-terminal-exec then reads xdg-terminals.list.
	if [ "$(gsettings get org.gnome.desktop.default-applications.terminal exec)" != "'xdg-terminal-exec'" ]; then
		gsettings set org.gnome.desktop.default-applications.terminal exec 'xdg-terminal-exec'
	fi
	echo "Ctrl+Alt+T: $(gsettings get org.gnome.settings-daemon.plugins.media-keys terminal)"
	FAVORITES="$(gsettings get org.gnome.shell favorite-apps)"
	if [[ "$FAVORITES" == *"'$ID'"* ]]; then
		echo "already in the dock"
	elif [ "$FAVORITES" = "@as []" ]; then
		gsettings set org.gnome.shell favorite-apps "['$ID']"
	else
		gsettings set org.gnome.shell favorite-apps "${FAVORITES%]}, '$ID']"
	fi
else
	echo "no session bus (ssh/tty?), skipping; run this script again from a desktop session"
fi

say "Done. Open a new Ghostty window to load the prompt colors and theme."
