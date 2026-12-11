#!/bin/bash
# Port the GNOME desktop setup from setup.sh to the COSMIC desktop.
#
#   1. Shortcuts: Super+arrows snap windows (COSMIC's Move action), Super+Shift+S
#      takes a screenshot, and the brightness keys change the monitor under the
#      cursor through cursor-brightness.sh. Through cosmic-window-keys, a Rust
#      tool this script builds with cargo: Super+` and Super+Shift+` cycle the
#      windows of the focused app, and Super+1..9 act on dock icon 1..9 like a
#      click (in place of COSMIC's Super+N = workspace N). Super+Shift+Left and
#      Right move the window to the other monitor.
#   2. Window switcher: a systemd user service runs cosmic-window-keys daemon.
#      While Super stays held after Super+`, it shows the app's windows, most
#      recently used first; releasing Super focuses the selected one, Super+Esc
#      cancels. Without the service, the keys still switch, with no panel.
#   3. Mouse: libinput speed MOUSE_SPEED (default 0.2528, the GNOME value) with
#      the adaptive profile, as GNOME had.
#   4. Keyboard: NumLock on at login, as GNOME had.
#   5. Brightness tools: ddcutil and the i2c group, as in setup.sh brightness.
#
# COSMIC reads RON files under ~/.config/cosmic and applies a change at once.
# This script owns the files it writes: it keeps a .bak-<time> copy of a file
# that differs, so a shortcut added in Settings must be added here to survive.
#
# Unchanged from GNOME, nothing to do here:
#   - Thumb-button scroll: input-remapper works below the desktop, and COSMIC
#     runs ~/.config/autostart/workflow-helper-scroll.desktop at login.
#   - Caps Lock = Enter: keyd works below the desktop.
#
# Usage:
#   ./ubuntu/setup_cosmic.sh                    safe to run again
#   KEYS=numpad ./ubuntu/setup_cosmic.sh        brightness on numpad 8/5
#   STEP=5 MOUSE_SPEED=0.4 ./ubuntu/setup_cosmic.sh
#
# KEYS and STEP mean what they mean in setup.sh brightness.
#
# Undo: rm the files this script prints, or restore their .bak-<time> copies;
# for the switcher, first: systemctl --user disable --now cosmic-window-keys
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
STAMP="$(date +%Y%m%d-%H%M%S)"
CFG="$HOME/.config/cosmic"
SHORTCUTS="$CFG/com.system76.CosmicSettings.Shortcuts/v1/custom"
MOUSE="$CFG/com.system76.CosmicComp/v1/input_default"
KEYBOARD="$CFG/com.system76.CosmicComp/v1/keyboard_config"
SERVICE="$HOME/.config/systemd/user/cosmic-window-keys.service"

KEYS="${KEYS:-fn,plusminus}"
STEP="${STEP:-10}"
MOUSE_SPEED="${MOUSE_SPEED:-0.2528}"

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

if ! [[ "$STEP" =~ ^[1-9][0-9]?$|^100$ ]]; then
	echo "STEP must be 1..100, got '$STEP'" >&2
	exit 1
fi
if ! [[ "$MOUSE_SPEED" =~ ^-?(0(\.[0-9]+)?|1(\.0+)?)$ ]]; then
	echo "MOUSE_SPEED must be -1..1 (libinput units), got '$MOUSE_SPEED'" >&2
	exit 1
fi
BRIGHTNESS=() # "<direction> <keysym>"
for keyset in ${KEYS//,/ }; do
	case "$keyset" in
	fn) BRIGHTNESS+=("up XF86MonBrightnessUp" "down XF86MonBrightnessDown") ;;
	plusminus) BRIGHTNESS+=("up KP_Add" "down KP_Subtract") ;;
	numpad) BRIGHTNESS+=("up KP_Up" "up KP_8" "down KP_Begin" "down KP_5") ;;
	*)
		echo "KEYS takes fn, plusminus, numpad (comma-separated), got '$KEYS'" >&2
		exit 1
		;;
	esac
done
if [ ${#BRIGHTNESS[@]} -eq 0 ]; then
	echo "KEYS is empty" >&2
	exit 1
fi

if [[ ${XDG_CURRENT_DESKTOP:-} != *COSMIC* ]]; then
	echo "warning: this session is '${XDG_CURRENT_DESKTOP:-unknown}', not COSMIC." >&2
	echo "The files still apply at the next COSMIC login." >&2
fi

# Writes stdin to $1. Keeps a .bak-<time> copy if $1 exists and differs.
# COSMIC rereads a file as soon as it changes, so the new file must appear in
# one rename: the temp file sits on the same filesystem, one directory up, out
# of the watched directory. A copy from /tmp let cosmic-comp read it empty.
install_file() {
	local dest=$1 tmp
	mkdir -p "$(dirname "$dest")"
	tmp=$(mktemp -p "$(dirname "$(dirname "$dest")")" .workflow-helper.XXXXXX)
	cat >"$tmp"
	chmod 644 "$tmp"
	if [ -f "$dest" ] && cmp -s "$tmp" "$dest"; then
		echo "already current: $dest"
		rm -f "$tmp"
		return
	fi
	[ -s "$dest" ] && cp -p "$dest" "$dest.bak-$STAMP" && echo "backup: $dest.bak-$STAMP"
	mv "$tmp" "$dest"
	echo "wrote $dest"
}

say "Installing ddcutil"
missing=()
for pkg in ddcutil i2c-tools; do
	dpkg -s "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
done
if [ ${#missing[@]} -gt 0 ]; then
	sudo apt-get install -y "${missing[@]}"
else
	echo "already installed"
fi
id -nG "$USER" | grep -qw i2c || sudo usermod -aG i2c "$USER"

# COSMIC has no action that cycles one app's windows (pop-os/cosmic-settings#961)
# or that opens dock icon N, so these keys run a small Wayland client instead.
say "Building cosmic-window-keys"
WINKEYS="${CARGO_HOME:-$HOME/.cargo}/bin/cosmic-window-keys"
if ! command -v cargo >/dev/null; then
	echo "no cargo: install Rust from https://rustup.rs and rerun. Skipping Super+\` and Super+1..9." >&2
	WINKEYS=
elif ! cargo install --locked --path "$HERE/cosmic-window-keys"; then
	echo "build failed. Skipping Super+\` and Super+1..9." >&2
	WINKEYS=
fi

if [ -n "$WINKEYS" ]; then
	say "Window switcher service"
	# Wanted by cosmic-session.target, so it never starts in a GNOME session.
	install_file "$SERVICE" <<EOF
[Unit]
Description=Window switcher for COSMIC (Super+grave, Super+1..9; workflow-helper)
PartOf=cosmic-session.target
After=cosmic-session.target

[Service]
ExecStart=$WINKEYS daemon
Restart=on-failure
RestartSec=1
# Apps that Super+N starts live in this unit's cgroup: a restart must not
# kill them.
KillMode=process

[Install]
WantedBy=cosmic-session.target
EOF
	systemctl --user daemon-reload
	systemctl --user enable cosmic-window-keys.service
	# Restart, so a running daemon picks up the binary just built.
	if systemctl --user is-active --quiet cosmic-session.target; then
		systemctl --user restart cosmic-window-keys.service
	fi
fi

say "Shortcuts"
# A custom entry replaces the default entry with the same modifiers and key.
# The defaults are in /usr/share/cosmic/com.system76.CosmicSettings.Shortcuts/v1/defaults.
{
	cat <<'EOF'
{
    // Snap like GNOME. On a floating window, Move snaps it to a half; a
    // second arrow at right angles makes a quarter, the opposite arrow
    // maximizes. On a tiled workspace, Move moves the window in the tree.
    // Super+Up toggles maximize, as in GNOME; Super+Shift+Up keeps the
    // default Move(Up) (top half, top quarters). Focus stays on Super+h/j/k/l.
    (modifiers: [Super], key: "Left"): Move(Left),
    (modifiers: [Super], key: "Right"): Move(Right),
    (modifiers: [Super], key: "Up"): Maximize,
    (modifiers: [Super], key: "Down"): Move(Down),
    // Super+Shift+Left/Right move the window to the monitor on that side and
    // keep it focused, as in GNOME. COSMIC also moves the pointer with it.
    (modifiers: [Super, Shift], key: "Left"): MoveToOutput(Left),
    (modifiers: [Super, Shift], key: "Right"): MoveToOutput(Right),

    (modifiers: [Super, Shift], key: "s"): System(Screenshot),

EOF
	if [ -n "$WINKEYS" ]; then
		echo "    // Like GNOME's Super+\`: next or previous window of the focused app."
		printf '    (modifiers: [Super], key: "grave", description: Some("Next window of this app (workflow-helper)")): Spawn("'\''%s'\'' next"),\n' "$WINKEYS"
		printf '    (modifiers: [Super, Shift], key: "grave", description: Some("Previous window of this app (workflow-helper)")): Spawn("'\''%s'\'' prev"),\n\n' "$WINKEYS"
		echo "    // Super+N acts on dock icon N like a click, as in GNOME and Windows."
		echo "    // It replaces COSMIC's Super+N = workspace N; Super+Ctrl+arrows still"
		echo "    // switch workspaces and Super+Shift+N still moves a window to one."
		for n in 1 2 3 4 5 6 7 8 9; do
			printf '    (modifiers: [Super], key: "%s", description: Some("Dock icon %s (workflow-helper)")): Spawn("'\''%s'\'' dock %s"),\n' "$n" "$n" "$WINKEYS" "$n"
		done
		echo
	fi
	for b in "${BRIGHTNESS[@]}"; do
		dir=${b% *}
		key=${b#* }
		printf '    (modifiers: [], key: "%s", description: Some("Brightness %s (workflow-helper)")): Spawn("env STEP=%s '\''%s'\'' %s"),\n' \
			"$key" "$dir" "$STEP" "$HERE/cursor-brightness.sh" "$dir"
	done
	echo "}"
} | install_file "$SHORTCUTS"

say "Mouse"
install_file "$MOUSE" <<EOF
(
    state: Enabled,
    acceleration: Some((
        profile: Some(Adaptive),
        speed: $MOUSE_SPEED,
    )),
)
EOF

say "Keyboard"
install_file "$KEYBOARD" <<'EOF'
(
    numlock_state: BootOn,
)
EOF

say "Checking"
if [ -n "${WAYLAND_DISPLAY:-}" ] && [[ ${XDG_CURRENT_DESKTOP:-} == *COSMIC* ]]; then
	if out=$(python3 -I "$HERE/cosmic-cursor-output.py"); then
		echo "monitor under the cursor: $out"
	else
		echo "cosmic-cursor-output.py failed; the brightness keys will not work" >&2
	fi
fi
# cosmic-comp logs a file it cannot parse and then uses the default.
sleep 1
journalctl --user -b --since "-1min" --no-pager 2>/dev/null | grep -iE "config error|failed to read config" || echo "no config errors in the log"

cat <<EOF

Shortcuts    : $SHORTCUTS
Mouse        : $MOUSE  (speed $MOUSE_SPEED)
Keyboard     : $KEYBOARD  (NumLock on from the next login)
Brightness   : $KEYS, $STEP% per press; try $HERE/cursor-brightness.sh down
Window keys  : ${WINKEYS:-not installed}; try cosmic-window-keys list
Switcher     : $(systemctl --user is-active cosmic-window-keys.service 2>/dev/null); log: journalctl --user -u cosmic-window-keys
EOF
