#!/bin/bash
#
# Machine setup for Ubuntu 24.04: packages, dev tools, desktop apps,
# thumb-button scroll mapping for every physical mouse currently plugged in,
# brightness keys that change the monitor under the cursor, and a big red mouse
# cursor.
#
# Best-effort: no `set -e`, so one broken install does not abort the rest, and
# every failure is listed at the end.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/mn297/workflow-helper/main/ubuntu/setup.sh | bash
#   ./setup.sh                          # everything
#   ./setup.sh apps                     # installs only
#   ./setup.sh scroll                   # thumb-scroll mapping only
#   SPEED=30 ./setup.sh scroll          # retune the scroll speed
#   DEVICE="USB OPTICAL MOUSE " ./setup.sh scroll   # one mouse only
#   ./setup.sh brightness               # brightness keys follow the cursor (X11 and Wayland)
#   KEYS=numpad ./setup.sh brightness   # numpad 8/5, not Fn keys + numpad +/-
#   STEP=5 ./setup.sh brightness        # 5% per press, not 10%
#   ./setup.sh astra                    # Astra Monitor: 5070 Ti VRAM in the top bar
#   ./setup.sh cursor                   # red cursor, black outline, 48 px
#   SIZE=64 ./setup.sh cursor           # 24, 32, 48, 64 or 96 px
#
set -uo pipefail

# -E so failures inside functions reach the ERR trap too.
set -E
FAILED=()
trap 'FAILED+=("line $LINENO: $BASH_COMMAND")' ERR
trap 'printf "\nfailures: %s\n" "${#FAILED[@]}"; printf "  %s\n" "${FAILED[@]:-none}"' EXIT

# Supports `curl -fsSL .../ubuntu/setup.sh | bash`: piped means there is no file on
# disk, so install git, clone the repo, and re-run from the clone.
if [ ! -f "${BASH_SOURCE[0]:-}" ]; then
	REPO_DIR="${WORKFLOW_HELPER_DIR:-$HOME/workflow-helper}"
	sudo apt update
	sudo apt install -y git curl ca-certificates
	[ -d "$REPO_DIR/.git" ] || git clone https://github.com/mn297/workflow-helper.git "$REPO_DIR"
	git -C "$REPO_DIR" remote set-url --push origin git@github.com:mn297/workflow-helper.git
	exec bash "$REPO_DIR/ubuntu/setup.sh" "$@" </dev/null
fi
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

SECTION="${1:-all}"
run_section() { [ "$SECTION" = all ] || [ "$SECTION" = "$1" ]; }

case "$SECTION" in
all | apps | scroll | brightness | astra | cursor) ;;
*)
	echo "Usage: $0 [all|apps|scroll|brightness|astra|cursor]" >&2
	exit 1
	;;
esac

# Comma-separated key sets for the brightness section.
KEYS="${KEYS:-fn,plusminus}"
if [ -z "${KEYS//,/}" ]; then
	echo "KEYS is empty" >&2
	exit 1
fi
for keyset in ${KEYS//,/ }; do
	case "$keyset" in
	fn | plusminus | numpad) ;;
	*)
		echo "KEYS takes fn, plusminus, numpad (comma-separated), got '$KEYS'" >&2
		exit 1
		;;
	esac
done

if ! [[ "${STEP:-10}" =~ ^[1-9][0-9]?$|^100$ ]]; then
	echo "STEP must be 1..100, got '$STEP'" >&2
	exit 1
fi

# Yaru ships these cursor sizes only.
case "${SIZE:-48}" in
24 | 32 | 48 | 64 | 96) ;;
*)
	echo "SIZE must be 24, 32, 48, 64 or 96, got '$SIZE'" >&2
	exit 1
	;;
esac

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

[ "$(id -u)" -eq 0 ] && {
	echo "Run as your normal user, not root." >&2
	exit 1
}

########################################################################## apps
if run_section apps; then

	say "Updating package lists"
	sudo apt update

	say "Installing essential build tools"
	sudo apt install -y \
		build-essential \
		cmake \
		git \
		gnupg \
		lsb-release \
		wget \
		ninja-build \
		ubuntu-drivers-common \
		pciutils \
		openjdk-17-jdk \
		xbindkeys \
		xdotool curl

	say "Installing Claude Code"
	curl -fsSL https://claude.ai/install.sh | bash

	# The apt repo returns 403/GPG mismatches, so resolve the latest deb from the
	# download API instead. Use cursor.com, not www (www 308-redirects).
	say "Installing Cursor"
	CURSOR_DEB_URL="$(curl -fsSL "https://cursor.com/api/download?platform=linux-x64&releaseTrack=stable" |
		python3 -c 'import json,sys; print(json.load(sys.stdin)["debUrl"])')"
	CURSOR_DEB="/tmp/cursor.deb"
	curl -fL "$CURSOR_DEB_URL" -o "$CURSOR_DEB"
	sudo apt install -y "$CURSOR_DEB"
	rm -f "$CURSOR_DEB"
	curl https://cursor.com/install -fsS | bash # cursor-agent CLI
	python3 "$HERE/ide/install.py" cursor

	# Per-terminal bash history so Up recalls only this terminal's commands
	# (including Cursor). Idempotent: skipped if already present.
	say "Installing per-terminal bash history"
	if grep -q '__hist_on_exit' "$HOME/.bashrc" 2>/dev/null; then
		echo "already in ~/.bashrc"
	else
		printf '\n' >>"$HOME/.bashrc"
		cat "$HERE/bash_history.sh" >>"$HOME/.bashrc"
	fi

	# gpuclean frees the display iGPU when the desktop turns slow; see gpu.md.
	say "Installing the gpuclean alias"
	if grep -q 'alias gpuclean=' "$HOME/.bashrc" 2>/dev/null; then
		echo "already in ~/.bashrc"
	else
		printf '\nalias gpuclean=%s\n' "'python3 $HERE/gpu_clean.py'" >>"$HOME/.bashrc"
	fi

	say "Installing uv"
	curl -LsSf https://astral.sh/uv/install.sh | sh

	say "Installing pixi"
	curl -fsSL https://pixi.sh/install.sh | bash

	say "Installing browsers via snap"
	sudo snap install chromium opera brave

	say "Installing Spotify via snap"
	sudo snap install spotify

	# Obsidian ships a deb, but the GitHub "latest release" is the Android APK,
	# so take the desktop version from desktop-releases.json and build the asset
	# URL from it. Snap is the fallback (official publisher, classic confinement).
	say "Installing Obsidian"
	OBSIDIAN_VERSION="$(curl -fsSL https://raw.githubusercontent.com/obsidianmd/obsidian-releases/master/desktop-releases.json |
		python3 -c 'import json,sys; print(json.load(sys.stdin)["latestVersion"])')"
	if [ "$(dpkg-query -W -f='${Version}' obsidian 2>/dev/null)" = "${OBSIDIAN_VERSION:-}" ]; then
		echo "already installed: obsidian $OBSIDIAN_VERSION"
	elif [ -n "${OBSIDIAN_VERSION:-}" ] &&
		curl -fL "https://github.com/obsidianmd/obsidian-releases/releases/download/v${OBSIDIAN_VERSION}/obsidian_${OBSIDIAN_VERSION}_amd64.deb" \
			-o /tmp/obsidian.deb; then
		sudo apt install -y /tmp/obsidian.deb
		rm -f /tmp/obsidian.deb
	else
		echo "deb unavailable, falling back to snap"
		sudo snap install obsidian --classic
	fi

	say "Installing xscreensaver"
	sudo apt install -y xscreensaver xscreensaver-gl-extra xscreensaver-data-extra

	# Windows-style screen snip: region select, copied to the clipboard and saved
	# to ~/Pictures/Screenshots. Uses GNOME's own screenshot UI rather than
	# flameshot/gnome-screenshot, so it also works under Wayland.
	say "Binding Super+Shift+S to the screenshot UI"
	if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ] && command -v gsettings >/dev/null; then
		gsettings set org.gnome.shell.keybindings show-screenshot-ui "['Print', '<Shift><Super>s']"
		gsettings get org.gnome.shell.keybindings show-screenshot-ui
	else
		echo "no session bus (ssh/tty?), skipping; run it later from a desktop session:"
		echo "  gsettings set org.gnome.shell.keybindings show-screenshot-ui \"['Print', '<Shift><Super>s']\""
	fi

	say "Installing flatpak + flathub"
	sudo apt install -y flatpak
	sudo apt install -y gnome-software-plugin-flatpak
	flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo

	say "Installing qBittorrent"
	sudo add-apt-repository -y ppa:qbittorrent-team/qbittorrent-stable
	sudo apt-get update && sudo apt-get install -y qbittorrent

	# keyd, for capslock -> enter
	say "Installing keyd"
	if [ ! -d "$HOME/keyd/.git" ]; then
		git clone https://github.com/rvaiya/keyd "$HOME/keyd"
	fi
	(cd "$HOME/keyd" && make && sudo make install)
	sudo systemctl enable --now keyd

	sudo mkdir -p /etc/keyd
	sudo tee /etc/keyd/default.conf >/dev/null <<'EOF'
[ids]

*

[main]

capslock = enter

EOF

	sudo keyd reload

	say "Installing Docker"
	sudo apt remove -y $(dpkg --get-selections docker.io docker-compose docker-compose-v2 docker-doc podman-docker containerd runc | cut -f1) || true

	sudo apt update
	sudo apt install -y ca-certificates curl
	sudo install -m 0755 -d /etc/apt/keyrings
	sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
	sudo chmod a+r /etc/apt/keyrings/docker.asc

	sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

	sudo apt update
	sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

	# Low priority
	say "Installing shfmt and blender"
	sudo snap install shfmt
	sudo snap install blender --classic

fi

######################################################################## scroll
# Map mouse thumb buttons 8/9 to continuous scroll up/down.
#
#   button 8 (BTN_SIDE / "back")     -> hold to scroll UP
#   button 9 (BTN_EXTRA / "forward") -> hold to scroll DOWN
#
# Uses input-remapper, which rewrites events at the evdev layer. That means it
# works on both X11 and Wayland, unlike `xinput set-button-map` (X11 only, and
# one notch per click with no hold-to-repeat).
#
# The wheel() macro loops while the button is held and emits both REL_WHEEL and
# REL_WHEEL_HI_RES, so smooth-scrolling apps (GTK, Firefox, Chrome) behave.
#
# input-remapper needs an EXCLUSIVE evdev grab on the mouse, so nothing else may
# hold one. HID++ daemons (OpenLogi, Solaar's rule engine, logiops) grab the same
# device, and whoever starts first wins: OpenLogi's user service runs on
# graphical-session.target, ahead of the XDG autostart that calls autoload, so it
# won the race every login and the daemon logged
#   "Cannot grab /dev/input/event22 ... Device or resource busy".
# The buttons still worked as back/forward (OpenLogi re-emitted them through its
# own virtual mouse), but the hold-to-scroll macro never fired. Do not install one
# of those alongside this.
if run_section scroll; then

	# Empty DEVICE = every physical mouse. Set it to bind only that name.
	DEVICE="${DEVICE-}"
	PRESET="${PRESET:-thumb-scroll}"
	SPEED="${SPEED:-120}" # notches/sec ~= SPEED/2 (rel_rate is 60 Hz)

	# Which evdev codes to map. 275/276 is what libinput reports as X11 buttons 8/9.
	UP_CODE="${UP_CODE:-275}"     # BTN_SIDE
	DOWN_CODE="${DOWN_CODE:-276}" # BTN_EXTRA

	# ------------------------------------------------------------- 1. install
	say "Installing input-remapper"
	if ! command -v input-remapper-control >/dev/null; then
		sudo apt-get update
		sudo apt-get install -y input-remapper
	else
		echo "already installed: $(dpkg-query -W -f'${Version}' input-remapper 2>/dev/null || echo present)"
	fi

	# The daemon does the injecting and must be up at boot. The package also ships
	# /etc/xdg/autostart/input-remapper-autoload.desktop, which runs
	# `input-remapper-control --command autoload` at login and applies the preset.
	# Only escalate if something actually needs changing, so reruns need no sudo.
	say "Enabling the daemon"
	if [ "$(systemctl is-enabled input-remapper-daemon.service 2>/dev/null)" = enabled ] &&
		systemctl is-active --quiet input-remapper-daemon.service; then
		echo "already enabled and running"
	else
		sudo systemctl enable --now input-remapper-daemon.service
		systemctl is-active input-remapper-daemon.service
	fi

	# ---------------------------------------------------- 2. write presets
	# input-remapper autoloads by exact device name, so a hardcoded mouse
	# (MX Master, G502, …) silently does nothing after a swap. Read names
	# from /proc/bus/input/devices — that does not need /dev/input access —
	# and write the same 8/9 mapping for every physical pointer.
	say "Writing preset '$PRESET' for connected mice"
	BOUND_FILE="$(mktemp)"
	DEVICE="$DEVICE" PRESET="$PRESET" SPEED="$SPEED" BOUND_FILE="$BOUND_FILE" \
		UP_CODE="$UP_CODE" DOWN_CODE="$DOWN_CODE" python3 - <<'PY'
import json, os, sys, evdev
from inputremapper.configs.preset import Preset
from inputremapper.configs.mapping import Mapping
from inputremapper.configs.input_config import InputCombination, InputConfig
from inputremapper.configs.global_config import GlobalConfig
try:
    from inputremapper.configs.paths import get_preset_path
except ImportError:  # 2.2.0 (Ubuntu 26.04) moved it onto PathUtils
    from inputremapper.configs.paths import PathUtils
    get_preset_path = PathUtils.get_preset_path

EV_KEY, EV_REL = 1, 2
REL_X, REL_Y = 0, 1

def physical_mice(path="/proc/bus/input/devices"):
    # Unique names, first occurrence wins. Skip virtual/forwarded nodes
    # (empty Phys, keyd, input-remapper) and anything that is not a
    # relative-XY pointer — keyboards and receivers that only have keys.
    found = {}
    for block in open(path).read().split("\n\n"):
        rec = {}
        for line in block.splitlines():
            if line.startswith("N: Name="):
                value = line.split("=", 1)[1]
                rec["name"] = value[1:-1] if value.startswith('"') and value.endswith('"') else value
            elif line.startswith("P: Phys="):
                rec["phys"] = line.split("=", 1)[1]
            elif line.startswith("B: EV="):
                rec["ev"] = int(line.split("=", 1)[1].split()[0], 16)
            elif line.startswith("B: REL="):
                rec["rel"] = int(line.split("=", 1)[1].split()[0], 16)
        name = rec.get("name") or ""
        phys = rec.get("phys") or ""
        ev, rel = rec.get("ev", 0), rec.get("rel", 0)
        if not phys or name.startswith(("keyd ", "input-remapper")):
            continue
        if not (ev & (1 << EV_KEY) and ev & (1 << EV_REL)):
            continue
        if not (rel & (1 << REL_X) and rel & (1 << REL_Y)):
            continue
        found.setdefault(name, None)
    return list(found)

wanted = os.environ.get("DEVICE") or None
mice = physical_mice()
if wanted:
    if wanted not in mice:
        shown = "\n".join(f"  {m!r}" for m in mice) or "  (none)"
        sys.exit(f"Device {wanted!r} not found. Plugged in:\n{shown}")
    mice = [wanted]
if not mice:
    sys.exit("No physical mouse found. Plug one in and rerun ./setup.sh scroll")

preset_name = os.environ["PRESET"]
speed = int(os.environ["SPEED"])
cfg = GlobalConfig()
cfg.load_config()
for name in mice:
    print(f"binding {name!r}")
    path = get_preset_path(name, preset_name)
    preset = Preset(path)
    for code, direction in ((int(os.environ["UP_CODE"]), "up"),
                            (int(os.environ["DOWN_CODE"]), "down")):
        preset.add(Mapping(
            input_combination=InputCombination(
                [InputConfig(type=evdev.ecodes.EV_KEY, code=code)]
            ),
            target_uinput="mouse",
            output_symbol=f"wheel({direction}, {speed})",
            mapping_type="key_macro",
            name=f"{evdev.ecodes.BTN[code]} -> scroll {direction}",
        ))
    preset.save()
    cfg.set_autoload_preset(name, preset_name)

with open(os.environ["BOUND_FILE"], "w") as f:
    json.dump(mice, f)
PY

	mapfile -t BOUND_NAMES < <(python3 -c 'import json,sys; [print(n) for n in json.load(open(sys.argv[1]))]' "$BOUND_FILE")
	rm -f "$BOUND_FILE"

	# ------------------------------------------------------------ 3. apply now
	# `start --device` asks the CLI process to resolve the mouse via
	# evdev.list_devices(). That returns nothing unless this session has
	# /dev/input (seat ACL or `input` group), so it reports "unknown
	# device" even when the daemon can see the mouse. `autoload` asks the
	# daemon, which already enumerated it.
	say "Applying"
	input-remapper-control --command stop-all >/dev/null 2>&1 || true
	input-remapper-control --command autoload

	sleep 2
	active=0
	for name in "${BOUND_NAMES[@]}"; do
		if grep -Fq "input-remapper ${name} forwarded" /proc/bus/input/devices; then
			echo "active: $name"
			active=1
		fi
	done
	if [ "$active" -eq 0 ]; then
		# Not fatal here: the grab may still be racing a HID++ daemon.
		echo "WARNING: injection did not come up. Check: journalctl -u input-remapper-daemon -n 40" >&2
	else
		say "Active — hold button 8 to scroll up, button 9 to scroll down."
	fi

	# input-remapper's own autoload only knows names already in config.json.
	# Re-run this section at login so a later mouse swap is picked up without
	# having to remember DEVICE=.
	say "Installing login autostart"
	mkdir -p "$HOME/.config/autostart"
	cat >"$HOME/.config/autostart/workflow-helper-scroll.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=workflow-helper thumb-scroll
Comment=Map mouse side buttons to hold-to-scroll for whatever mice are plugged in
Exec=/bin/bash $HERE/setup.sh scroll
X-GNOME-Autostart-enabled=true
EOF

	cat <<EOF

Speed        : $SPEED  (~$((SPEED / 2)) notches/sec)
Bound        :$(printf ' %q' "${BOUND_NAMES[@]}")
Autoload     : ~/.config/input-remapper-2/config.json
Login bind   : ~/.config/autostart/workflow-helper-scroll.desktop

Retune       : SPEED=30 ./setup.sh scroll
One mouse    : DEVICE='the evdev name' ./setup.sh scroll
Disable      : input-remapper-control --command stop-all
Re-enable    : input-remapper-control --command autoload
GUI          : input-remapper-gtk

If the wrong buttons respond, find your real codes with
  sudo evtest        # pick the mouse, press the thumb buttons
and rerun with e.g.  UP_CODE=278 DOWN_CODE=277 ./setup.sh scroll

If nothing responds, check for another process grabbing the mouse:
  journalctl -u input-remapper-daemon -n 40 | grep -i grab
A "Device or resource busy" there means a HID++ daemon (OpenLogi, Solaar,
logiops) took the device first. Stop and mask it, then rerun this section.
EOF

fi

#################################################################### brightness
# Brightness keys follow the mouse: each press changes the monitor the cursor is
# on, STEP% (default 10) per press. The laptop panel goes through logind,
# external monitors through DDC/CI. The logic lives in cursor-brightness.sh;
# this section installs the tools and binds the keys.
#
#   KEYS=fn,plusminus (default)  Fn brightness keys and numpad +/-
#   KEYS=numpad                  numpad 8 = up, numpad 5 = down
#
# Sets combine with commas. The keys are GNOME custom shortcuts, so the shell
# owns the grab and redoes it after every keymap change. xbindkeys did not
# survive that: typing on another keyboard changes the keymap, and its grabs
# then went silent until it restarted. Numpad 8/5 bind both keysyms of each key
# (KP_Up and KP_8, KP_Begin and KP_5), so the NumLock state does not matter.
#
# A key takes one shortcut only, so with fn in KEYS, GNOME's own brightness
# bindings are cleared; without fn they are restored. GNOME 46 keeps them in
# gsd-media-keys, which holds its old grab until it restarts, so the section
# restarts it. GNOME 49+ keeps them in the shell, which regrabs at once.
#
# On X11 the script finds the cursor with xdotool. Wayland gives other programs
# no global cursor, so the section also installs the GNOME Shell extension
# cursor-brightness@workflow-helper, which tells the script the monitor under
# the cursor. The shell loads a new extension only at login.
if run_section brightness; then

	BINDINGS=() # "<direction>:<keysym>"
	for keyset in ${KEYS//,/ }; do
		case "$keyset" in
		fn) BINDINGS+=(up:XF86MonBrightnessUp down:XF86MonBrightnessDown) ;;
		plusminus) BINDINGS+=(up:KP_Add down:KP_Subtract) ;;
		numpad) BINDINGS+=(up:KP_Up up:KP_8 down:KP_Begin down:KP_5) ;;
		esac
	done
	STEP="${STEP:-10}"

	say "Installing ddcutil, xdotool"
	missing=()
	for pkg in ddcutil i2c-tools xdotool; do
		dpkg -s "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
	done
	if [ ${#missing[@]} -gt 0 ]; then
		sudo apt-get install -y "${missing[@]}"
	else
		echo "already installed"
	fi
	# ddcutil's udev rule already gives the desktop user the display buses. The
	# group also covers sessions without a seat (ssh).
	id -nG "$USER" | grep -qw i2c || sudo usermod -aG i2c "$USER"
	ddcutil detect --brief

	say "Binding brightness keys ($KEYS)"
	MEDIA_KEYS=org.gnome.settings-daemon.plugins.media-keys
	CUSTOM=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings
	EXT_UUID=cursor-brightness@workflow-helper
	EXT_DIR="$HOME/.local/share/gnome-shell/extensions"
	if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ] && command -v gsettings >/dev/null; then
		if gsettings get org.gnome.shell.keybindings screen-brightness-up >/dev/null 2>&1; then
			FN_SCHEMA=org.gnome.shell.keybindings # GNOME 49+
			FN_KEYS=(screen-brightness-up screen-brightness-down)
		else
			FN_SCHEMA=$MEDIA_KEYS
			FN_KEYS=(screen-brightness-up-static screen-brightness-down-static)
		fi
		for key in "${FN_KEYS[@]}"; do
			if [[ ",$KEYS," == *,fn,* ]]; then
				gsettings set "$FN_SCHEMA" "$key" "[]"
			else
				gsettings reset "$FN_SCHEMA" "$key"
			fi
		done

		# Keep the user's other custom shortcuts, replace ours.
		paths=()
		for p in $(gsettings get "$MEDIA_KEYS" custom-keybindings | grep -o "'[^']*'" | tr -d "'"); do
			if [[ $p == "$CUSTOM"/workflow-helper-brightness-* ]]; then
				dconf reset -f "$p"
			else
				paths+=("$p")
			fi
		done
		i=0
		for b in "${BINDINGS[@]}"; do
			p="$CUSTOM/workflow-helper-brightness-$i/"
			gsettings set "$MEDIA_KEYS.custom-keybinding:$p" name "Brightness ${b%%:*} (workflow-helper)"
			gsettings set "$MEDIA_KEYS.custom-keybinding:$p" command "env STEP=$STEP '$HERE/cursor-brightness.sh' ${b%%:*}"
			gsettings set "$MEDIA_KEYS.custom-keybinding:$p" binding "${b#*:}"
			paths+=("$p")
			i=$((i + 1))
		done
		list=$(printf "'%s', " "${paths[@]}")
		gsettings set "$MEDIA_KEYS" custom-keybindings "[${list%, }]"

		# The service unit refuses a manual restart; its target does not.
		systemctl --user restart org.gnome.SettingsDaemon.MediaKeys.target

		say "Installing the GNOME Shell extension $EXT_UUID"
		mkdir -p "$EXT_DIR"
		ln -sfn "$HERE/$EXT_UUID" "$EXT_DIR/$EXT_UUID"
		enabled=$(gsettings get org.gnome.shell enabled-extensions)
		if [[ $enabled == *"'$EXT_UUID'"* ]]; then
			echo "already enabled"
		elif [ "$enabled" = "@as []" ]; then
			gsettings set org.gnome.shell enabled-extensions "['$EXT_UUID']"
		else
			gsettings set org.gnome.shell enabled-extensions "${enabled%]}, '$EXT_UUID']"
		fi
	else
		echo "no session bus (ssh/tty?): run this section from the desktop session" >&2
	fi

	# Earlier versions bound the keys with xbindkeys. Remove that block, so one
	# press does not run the script twice.
	RC="$HOME/.xbindkeysrc"
	if [ -f "$RC" ] && grep -q '^# >>> workflow-helper brightness >>>$' "$RC"; then
		sed -i '/^# >>> workflow-helper brightness >>>$/,/^# <<< workflow-helper brightness <<<$/d' "$RC"
		pkill -x xbindkeys || true
		if grep -qvE '^[[:space:]]*(#|$)' "$RC"; then
			[ -n "${DISPLAY:-}" ] && xbindkeys
		else
			rm -f "$RC"
		fi
		echo "removed the old xbindkeys binding"
	fi

	if [ -n "${WAYLAND_DISPLAY:-}" ] && ! busctl --user call org.gnome.Shell /org/workflowhelper/CursorBrightness \
		org.workflowhelper.CursorBrightness GetConnector >/dev/null 2>&1; then
		echo "Wayland: log out and back in once, so GNOME Shell loads $EXT_UUID." >&2
	fi

	cat <<EOF

Keys         : $KEYS  (${BINDINGS[*]})
Bindings     : Settings > Keyboard > Custom Shortcuts, "Brightness ... (workflow-helper)"
Step         : $STEP%  (change: STEP=5 ./setup.sh brightness)
Try it       : $HERE/cursor-brightness.sh down

The first press on an external monitor takes ~3 s: it scans the i2c buses
for the monitor's EDID and caches the bus until reboot. Later presses take
~0.3 s. If a monitor never responds, turn on DDC/CI in its on-screen menu.
EOF

fi

######################################################################## astra
# RTX 5070 Ti memory in the GNOME top bar. Needs a graphical session.
if run_section astra; then
	say "Installing Astra Monitor"
	if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
		"$HERE/astra-monitor.sh"
	else
		echo "no session bus (ssh/tty?), skipping; run it later from a desktop session:"
		echo "  $HERE/astra-monitor.sh"
	fi
fi

####################################################################### cursor
# Red mouse cursor with a black outline, SIZE px (default 48; GNOME default 24).
# red-cursor.py copies the Yaru cursors into ~/.icons/Yaru-Red and recolors
# them: the black fill turns red, the white outline turns black. libXcursor
# reads ~/.icons, so Xorg apps (Chromium, Electron) see the theme as well.
# Apps that are already open keep the old cursor until they restart.
if run_section cursor; then
	SIZE="${SIZE:-48}"
	CURSOR_THEME=Yaru-Red

	say "Building $CURSOR_THEME in ~/.icons"
	python3 -I "$HERE/red-cursor.py" /usr/share/icons/Yaru "$HOME/.icons/$CURSOR_THEME" "$CURSOR_THEME"

	say "Setting the cursor to $CURSOR_THEME, $SIZE px"
	if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ] && command -v gsettings >/dev/null; then
		gsettings set org.gnome.desktop.interface cursor-theme "$CURSOR_THEME"
		gsettings set org.gnome.desktop.interface cursor-size "$SIZE"
		echo "theme $(gsettings get org.gnome.desktop.interface cursor-theme), size $(gsettings get org.gnome.desktop.interface cursor-size)"
	else
		echo "no session bus (ssh/tty?), skipping; run it later from a desktop session:"
		echo "  SIZE=$SIZE $HERE/setup.sh cursor"
	fi

	cat <<EOF

Theme        : ~/.icons/$CURSOR_THEME
Resize       : SIZE=64 ./setup.sh cursor   (24, 32, 48, 64, 96)
Undo         : gsettings reset org.gnome.desktop.interface cursor-theme
               gsettings reset org.gnome.desktop.interface cursor-size
EOF

fi
