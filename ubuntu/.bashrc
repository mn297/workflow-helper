gquick() {
	if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
		echo "Not inside a git repository"
		return 1
	fi

	case "$1" in
	--amend)
		git add .

		if [ "$2" = "--message" ] || [ "$2" = "-m" ]; then
			if [ -z "$3" ]; then
				echo "Usage: gquick --amend -m \"message\""
				return 1
			fi

			git commit --amend -m "$3"
		else
			git commit --amend
		fi

		git push --force-with-lease
		;;

	--fixup)
		git add .
		git commit --fixup=HEAD
		git push
		;;

	-m | --message)
		if [ -z "$2" ]; then
			echo "Usage: gquick -m \"message\""
			return 1
		fi

		git add .
		git commit -m "$2"
		git push
		;;

	"")
		echo "Usage:"
		echo "  gquick -m \"message\""
		echo "  gquick --amend"
		echo "  gquick --amend -m \"message\""
		echo "  gquick --fixup"
		return 1
		;;

	*)
		git add .
		git commit -m "$*"
		git push
		;;
	esac
}

# alias sros='source /opt/ros/noetic/setup.bash'
# alias sros='source /opt/ros/noetic/setup.bash && [ -f devel/setup.bash ] && source devel/setup.bash'
# alias kros='killall -9 roscore rosmaster rosout roslaunch rosmaster; rosnode cleanup ; rosnode kill -a ; killall -9 gzclient ; killall -9 gzserver ;'

# ROS
alias sros='source /opt/ros/${ROS_DISTRO}/setup.bash && if [ -f "./install/setup.bash" ]; then source ./install/setup.bash; fi'
# . "$HOME/.local/bin/env"
senv() {
	if [ -f .venv/bin/activate ]; then
		source .venv/bin/activate
	else
		echo "No virtual environment found"
	fi
}
ROS_DISTRO="jazzy"
export QT_QPA_PLATFORM=xcb
alias sros='source /opt/ros/${ROS_DISTRO}/setup.bash && if [ -f "./install/setup.bash" ]; then source ./install/setup.bash; fi'
ccb() {
	colcon build --parallel-workers $(nproc)
}
cros() {
	if [ -n "$1" ]; then
		rm -rf build/"$1" install/"$1" log/"$1"
	else
		rm -rf build install log
	fi
}
kros() {
	echo "Nuking ROS 2 / Gazebo / RViz related processes..."
	# Only kill when pgrep finds PIDs (empty kill -9 can error / touch wrong targets)
	_kros_kill() {
		local p
		p=$(pgrep -f "$1" 2>/dev/null) || true
		[ -n "$p" ] && kill -9 $p 2>/dev/null
	}
	# CLI + common node names (many never contain the substring "ros2" in argv)
	for _pat in \
		'ros2' \
		'apriltag_node' \
		'component_container' \
		'ros2_control_node' \
		'static_transform_publisher' \
		'joint_state_publisher' \
		'robot_state_publisher' \
		'controller_manager' \
		'move_group' \
		'rviz2' \
		'gz sim' \
		'gz_ros' \
		'ros_gz' \
		'foxglove_bridge' \
		'z1_ctrl' \
		'ruby.*gz' \
		'realsense2_camera' \
		'ros-args'; do
		_kros_kill "$_pat"
	done
	# Installed ROS nodes: full path in argv is typical (catches stragglers like apriltag_node)
	if [ -n "${ROS_DISTRO:-}" ]; then
		_kros_kill "/opt/ros/${ROS_DISTRO}/lib/"
	fi
	ros2 daemon stop 2>/dev/null || true
	echo "Done."
}
sros

# NVIDIA Omniverse
ssim() {
	# Strip everything sros (and /opt/ros/jazzy/setup.bash) injected
	unset ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION ROS_LOCALHOST_ONLY \
		ROS_DOMAIN_ID AMENT_PREFIX_PATH COLCON_PREFIX_PATH \
		CMAKE_PREFIX_PATH ROS_AUTOMATIC_DISCOVERY_RANGE \
		RMW_IMPLEMENTATION _colcon_cd_root

	# Scrub PATH, LD_LIBRARY_PATH, PYTHONPATH, PKG_CONFIG_PATH of any /opt/ros entries
	_strip_ros() {
		echo "$1" | tr ':' '\n' | grep -v '/opt/ros/' | grep -v '^$' | paste -sd: -
	}
	export PATH=$(_strip_ros "$PATH")
	export LD_LIBRARY_PATH=$(_strip_ros "${LD_LIBRARY_PATH:-}")
	export PYTHONPATH=$(_strip_ros "${PYTHONPATH:-}")
	export PKG_CONFIG_PATH=$(_strip_ros "${PKG_CONFIG_PATH:-}")
	unset -f _strip_ros

	# Source Isaac Sim's 3.11 Jazzy underlay + overlay
	local ISAAC_WS=~/IsaacSim-ros_workspaces/build_ws/jazzy
	source "$ISAAC_WS/jazzy_ws/install/setup.bash"
	source "$ISAAC_WS/isaac_sim_ros_ws/install/setup.bash"

	# Sanity check
	echo "ROS env now points at:"
	echo "  AMENT_PREFIX_PATH=$AMENT_PREFIX_PATH" | tr ':' '\n' | head -5
	python3 -c "import sys; print(f'  python: {sys.version.split()[0]}')" 2>/dev/null

	# Launch Isaac Sim (source build in workspace)
	# cd "$HOME/IsaacSim/_build/linux-x86_64/release" && ./isaac-sim.sh
}
alias isaacsim_custom='cd "$HOME/IsaacSim_5.1.0/_build/linux-x86_64/release" && ./isaac-sim.sh'

senvi() {
	export LD_LIBRARY_PATH=./env_isaaclab/lib/python3.11/site-packages/nvidia/cu13/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}

	source ./env_isaaclab/bin/activate
}

# For reference
kros() {
	echo "Nuking ROS 2 / Gazebo / RViz and related processes..."
	# Only kill when pgrep finds PIDs (empty kill -9 can error / touch wrong targets)
	_kros_kill() {
		local p
		p=$(pgrep -f "$1" 2>/dev/null) || true
		[ -n "$p" ] && kill -9 $p 2>/dev/null
	}
	# CLI + common node names (many never contain the substring "ros2" in argv)
	for _pat in \
		'ros2' \
		'rqt' \
		'launch_ros' \
		'component_container' \
		'component_container_mt' \
		'composable_node' \
		'ros2_control_node' \
		'controller_manager' \
		'spawner' \
		'robot_state_publisher' \
		'joint_state_publisher' \
		'joint_state_broadcaster' \
		'static_transform_publisher' \
		'move_group' \
		'moveit' \
		'move_group_.*moveit' \
		'servo_node' \
		'rviz2' \
		'rviz' \
		'apriltag_node' \
		'aruco' \
		'image_proc' \
		'depth_image_proc' \
		'image_transport' \
		'stereo_image_proc' \
		'pointcloud_to_laserscan' \
		'realsense2_camera' \
		'v4l2_camera' \
		'camera_ros' \
		'gz sim' \
		'gz_ros' \
		'gz_ros2_control' \
		'ros_gz' \
		'ros_gz_bridge' \
		'ros_gz_image' \
		'ros_gz_sim' \
		'gzclient' \
		'gzserver' \
		'ign gazebo' \
		'ignition-gazebo' \
		'ruby.*gz' \
		'gazebo_ros' \
		'gazebo_ros2' \
		'foxglove_bridge' \
		'rosbridge' \
		'rosapi' \
		'ros1_bridge' \
		'topic_tools' \
		'zenoh-bridge-ros' \
		'bt_navigator' \
		'planner_server' \
		'controller_server' \
		'smoother_server' \
		'behavior_server' \
		'waypoint_follower' \
		'lifecycle_manager' \
		'amcl' \
		'collision_monitor' \
		'velocity_smoother' \
		'docking_server' \
		'route_server' \
		'gps_waypoint_follower' \
		'slam_toolbox' \
		'cartographer' \
		'map_server' \
		'map_saver' \
		'ekf_node' \
		'ekf_localization_node' \
		'navsat_transform' \
		'robot_localization' \
		'teleop_twist' \
		'twist_mux' \
		'joy_node' \
		'interactive_markers' \
		'z1_ctrl' \
		'webots_ros2' \
		'ros-args'; do
		_kros_kill "$_pat"
	done
	# Installed ROS nodes: full path in argv is typical (catches stragglers like apriltag_node)
	if [ -n "${ROS_DISTRO:-}" ]; then
		_kros_kill "/opt/ros/${ROS_DISTRO}/lib/"
	fi
	# Also sweep workspace install prefixes from typical colcon layouts (colon-separated)
	if [ -n "${COLCON_PREFIX_PATH:-}" ]; then
		IFS=: read -r -a _kros_ws <<<"${COLCON_PREFIX_PATH}"
		for _ws in "${_kros_ws[@]}"; do
			[ -n "$_ws" ] && _kros_kill "${_ws}/lib/"
		done
	fi
	# Clean up any leftover ROS2 daemon (stale graph cache)
	ros2 daemon stop 2>/dev/null || true
	echo "Done."
}
sros

# KEEP THIS FOR REFERENCE
# kros() {
# 	echo "Nuking ROS 2 / Gazebo / RViz related processes..."
# 	# Only kill when pgrep finds PIDs (empty kill -9 can error / touch wrong targets)
# 	_kros_kill() {
# 		local p
# 		p=$(pgrep -f "$1" 2>/dev/null) || true
# 		[ -n "$p" ] && kill -9 $p 2>/dev/null
# 	}
# 	# CLI + common node names (many never contain the substring "ros2" in argv)
# 	for _pat in \
# 		'ros2' \
# 		'apriltag_node' \
# 		'component_container' \
# 		'ros2_control_node' \
# 		'static_transform_publisher' \
# 		'joint_state_publisher' \
# 		'robot_state_publisher' \
# 		'controller_manager' \
# 		'move_group' \
# 		'rviz2' \
# 		'gz sim' \
# 		'gz_ros' \
# 		'ros_gz' \
# 		'foxglove_bridge' \
# 		'z1_ctrl' \
# 		'ruby.*gz' \
# 		'realsense2_camera' \
# 		'ros-args' \
# 		; do
# 		_kros_kill "$_pat"
# 	done
# 	# Installed ROS nodes: full path in argv is typical (catches stragglers like apriltag_node)
# 	if [ -n "${ROS_DISTRO:-}" ]; then
# 		_kros_kill "/opt/ros/${ROS_DISTRO}/lib/"
# 	fi
# 	ros2 daemon stop 2>/dev/null || true
# 	echo "Done."
# }

gsettings set org.gnome.desktop.interface enable-animations false

# WSL graphics settings
export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA
export MESA_NO_VULKAN=1
# export MESA_LOADER_DRIVER_OVERRIDE=iris
# export MESA_LOADER_DRIVER_OVERRIDE=d3d12

# export DISPLAY=$(ip route list default | awk '{print $3}'):0
# export DISPLAY=:0

export LIBGL_ALWAYS_SOFTWARE=1
# unset LIBGL_ALWAYS_SOFTWARE

# export LIBGL_ALWAYS_INDIRECT=1
# export LIBGL_ALWAYS_INDIRECT=0

# fzf: Ctrl-R history, Ctrl-T files, Alt-C cd
if [ -f /usr/share/doc/fzf/examples/key-bindings.bash ]; then
	source /usr/share/doc/fzf/examples/key-bindings.bash
fi
if [ -f /usr/share/doc/fzf/examples/completion.bash ]; then
	source /usr/share/doc/fzf/examples/completion.bash
fi


# gfx: graphics audit. With no part named, it prints both reports.
#   gfx [stack|gpu] [--sudo]
#   stack   OS, display manager, login sessions, compositor, display sockets (gfxcheck)
#   gpu     GPUs, VRAM/GTT use, OpenGL and Vulkan devices (gfxcheck_gpu)
#   --sudo  adds socket owners, kernel memory logs and AMD GEM allocations
# Drop the old `alias gfx=gfxcheck` first: on re-source, bash would expand it
# and define the function below as gfxcheck instead.
unalias gfx 2>/dev/null
gfx() {
    local part=all sudo= arg
    for arg in "$@"; do
        case "$arg" in
            stack | gpu) part=$arg ;;
            --sudo) sudo=--sudo ;;
            *)
                echo "usage: gfx [stack|gpu] [--sudo]" >&2
                return 2
                ;;
        esac
    done
    case "$part" in
        stack) gfxcheck $sudo ;;
        gpu) gfxcheck_gpu $sudo ;;
        all)
            gfxcheck $sudo
            gfxcheck_gpu $sudo
            ;;
    esac
}

gfxcheck() {
    local sid seat_type seat_de dm dir
    local cyan='\033[1;36m'
    local green='\033[1;32m'
    local yellow='\033[1;33m'
    local reset='\033[0m'

    printf "\n${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"
    printf "${cyan}       LINUX GRAPHICS STACK AUDIT          ${reset}\n"
    printf "${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"

    printf "\n${green}[1] OPERATING SYSTEM${reset}\n"
    grep '^PRETTY_NAME=' /etc/os-release
    uname -r

    printf "\n${green}[2] ENVIRONMENT VARIABLES (hints only)${reset}\n"
    printf "XDG_CURRENT_DESKTOP : %s\n" "${XDG_CURRENT_DESKTOP:-unset}"
    printf "DESKTOP_SESSION     : %s\n" "${DESKTOP_SESSION:-unset}"
    printf "XDG_SESSION_TYPE    : %s\n" "${XDG_SESSION_TYPE:-unset}"
    printf "XDG_SESSION_ID      : %s\n" "${XDG_SESSION_ID:-unset}"
    printf "WAYLAND_DISPLAY     : %s\n" "${WAYLAND_DISPLAY:-unset}"
    printf "DISPLAY             : %s\n" "${DISPLAY:-unset}"

    printf "\n${green}[3] DISPLAY MANAGER${reset}\n"
    systemctl show display-manager.service \
        -p Id -p ActiveState -p SubState -p FragmentPath

    if [ -f /etc/X11/default-display-manager ]; then
        cat /etc/X11/default-display-manager
    fi

    printf "\n${green}[4] ALL LOGIN SESSIONS${reset}\n"
    loginctl list-sessions --no-pager

    loginctl list-sessions --no-legend --no-pager |
        awk '{print $1}' |
        while read -r sid; do
            printf "\n--- Session %s ---\n" "$sid"
            loginctl show-session "$sid" \
                -p Name -p Type -p Desktop \
                -p Class -p Active -p Remote \
                -p State -p Seat -p Service -p Leader
        done

    printf "\n${green}[5] ACTIVE LOCAL SEAT${reset}\n"
    loginctl seat-status seat0 --no-pager

    sid=$(loginctl show-seat seat0 \
        -p ActiveSession --value 2>/dev/null)

    seat_type="unknown"
    seat_de="unknown"

    if [ -n "$sid" ]; then
        seat_type=$(loginctl show-session "$sid" \
            -p Type --value 2>/dev/null)
        seat_de=$(loginctl show-session "$sid" \
            -p Desktop --value 2>/dev/null)
    fi

    printf "\nActive session : %s\n" "${sid:-unknown}"
    printf "Session type   : %s\n" "${seat_type:-unknown}"
    printf "Desktop        : %s\n" "${seat_de:-unknown}"

    printf "\n${green}[6] RUNNING GRAPHICS PROCESSES${reset}\n"
    ps -ww -eo user,pid,ppid,comm,args |
        awk 'NR==1 || $4 ~ /^(Xorg|Xwayland|X|Xvfb|Xvnc|gnome-shell|mutter|kwin_wayland|kwin_x11|cosmic-comp|xfwm4|sway|Hyprland|weston|cinnamon|marco|openbox|i3|niri|labwc|wayfire|river|gdm3|gdm|sddm|lightdm|cosmic-greeter)$/'

    printf "\n${green}[7] ACTUAL DISPLAY SOCKETS${reset}\n"

    if [ "${1:-}" = "--sudo" ]; then
        sudo ss -xlp | grep -E 'wayland-[0-9]+|[.]X11-unix/'
    else
        ss -xlp | grep -E 'wayland-[0-9]+|[.]X11-unix/'
    fi

    printf "\n${green}[8] AVAILABLE DESKTOP SESSIONS${reset}\n"

    for dir in /usr/share/xsessions /usr/share/wayland-sessions; do
        printf "\n%s:\n" "$dir"
        if [ -d "$dir" ]; then
            ls -1 "$dir"
        else
            printf "(directory not present)\n"
        fi
    done

    printf "\n${green}[9] INSTALLED GRAPHICS PACKAGES${reset}\n"

    if command -v dpkg-query >/dev/null 2>&1; then
        dpkg-query -W \
            -f='${db:Status-Abbrev} ${binary:Package} ${Version}\n' \
            2>/dev/null |
            awk '$1=="ii"' |
            grep -Ei 'gnome-shell|gnome-session|plasma-desktop|plasma-workspace|cosmic-session|cosmic-comp|xfce4-session|cinnamon-session|gdm3|sddm|lightdm|cosmic-greeter|xserver-xorg-core|xwayland|mutter|kwin'
    else
        printf "Package check currently supports Debian-based systems.\n"
    fi

    printf "\n${green}[10] GRAPHICAL STACK DIAGRAM${reset}\n\n"

    dm=$(systemctl show display-manager.service \
        -p Id --value 2>/dev/null)

    printf "  Display manager : %s\n" "${dm:-unknown}"
    printf "          │ launches session\n"
    printf "          ▼\n"
    printf "  Desktop         : %s\n" "${seat_de:-unknown}"
    printf "  Session type    : %s\n\n" "${seat_type:-unknown}"

    case "$seat_type" in
        wayland)
            cat <<'EOF'
  ┌─────────────────┐   ┌─────────────────┐
  │ Native Wayland  │   │ Legacy X11 apps │
  │      apps       │   └────────┬────────┘
  └────────┬────────┘            │
           │             ┌───────▼─────────┐
           │             │    XWayland     │
           │             │  (if running)   │
           │             └───────┬─────────┘
           │                     │
           ▼                     ▼
  ┌───────────────────────────────────────┐
  │          WAYLAND COMPOSITOR           │
  │   Mutter / KWin / cosmic-comp / etc.  │
  └──────────────────┬────────────────────┘
                     │
  ┌──────────────────▼────────────────────┐
  │          Linux kernel / DRM           │
  │              GPU driver               │
  └──────────────────┬────────────────────┘
                     │
                     ▼
                  DISPLAY
EOF
            printf "\n${green}LOGIND REPORTS: WAYLAND${reset}\n"
            ;;
        x11)
            cat <<'EOF'
  ┌───────────────────────────────────────┐
  │             Applications              │
  └──────────────────┬────────────────────┘
                     │
  ┌──────────────────▼────────────────────┐
  │      Window manager / compositor      │
  │       Mutter / KWin / Xfwm4 / etc.     │
  └──────────────────┬────────────────────┘
                     │
  ┌──────────────────▼────────────────────┐
  │              XORG SERVER              │
  └──────────────────┬────────────────────┘
                     │
  ┌──────────────────▼────────────────────┐
  │          Linux kernel / DRM           │
  │              GPU driver               │
  └──────────────────┬────────────────────┘
                     │
                     ▼
                  DISPLAY
EOF
            printf "\n${yellow}LOGIND REPORTS: X11${reset}\n"
            ;;
        *)
            printf "${yellow}No confirmed Wayland/X11 seat0 session.${reset}\n"
            printf "Inspect processes and sockets above.\n"
            ;;
    esac

    printf "\n${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"
    printf "Cross-check logind against processes and sockets.\n"
    printf "XWayland does NOT imply a native X11 desktop.\n"
    printf "${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n\n"
}

gfxcheck_gpu() {
    local card dev name driver pci vendor
    local kind total used pct busy connector
    local minor debugfile
    local cyan='\033[1;36m'
    local green='\033[1;32m'
    local reset='\033[0m'

    printf "\n${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"
    printf "${cyan}       GPU & GRAPHICS MEMORY AUDIT         ${reset}\n"
    printf "${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"

    printf "\n${green}[GPU 1] HARDWARE & DRIVERS${reset}\n"
    lspci -nnk | grep -EA4 'VGA|3D controller|Display controller'

    printf "\n${green}[GPU 2] SYSTEM RAM & SWAP${reset}\n"
    free -h

    printf "\n${green}[GPU 3] DRM GPU MEMORY & UTILIZATION${reset}\n"

    for card in /sys/class/drm/card[0-9]*; do
        name=$(basename "$card")

        case "$name" in
            *-*) continue ;;
        esac

        dev="$card/device"
        [ -e "$dev/vendor" ] || continue

        driver=$(basename "$(readlink -f "$dev/driver")")
        pci=$(basename "$(readlink -f "$dev")")
        vendor=$(cat "$dev/vendor")

        printf "\n${cyan}┌─ %s | %s | %s${reset}\n" "$name" "$pci" "$driver"
        lspci -s "$pci"

        case "$vendor" in
            0x1002) echo "Vendor: AMD" ;;
            0x10de) echo "Vendor: NVIDIA" ;;
            0x8086) echo "Vendor: Intel" ;;
        esac

        for kind in vram vis_vram gtt; do
            [ -r "$dev/mem_info_${kind}_total" ] || continue
            [ -r "$dev/mem_info_${kind}_used" ] || continue

            total=$(cat "$dev/mem_info_${kind}_total")
            used=$(cat "$dev/mem_info_${kind}_used")

            pct=$(awk -v u="$used" -v t="$total" \
                'BEGIN {printf "%.1f", (t>0 ? u/t*100 : 0)}')

            printf "\n  %-12s %s / %s (%s%%)\n" \
                "$kind" \
                "$(numfmt --to=iec-i --suffix=B "$used")" \
                "$(numfmt --to=iec-i --suffix=B "$total")" \
                "$pct"

            awk -v p="$pct" 'BEGIN {
                printf "  ["
                for(i=0;i<30;i++)
                    printf "%s", (i<p*30/100 ? "█" : "░")
                printf "]\n"
            }'
        done

        if [ -r "$dev/gpu_busy_percent" ]; then
            busy=$(cat "$dev/gpu_busy_percent")
            printf "\n  GPU utilization : %s%%\n" "$busy"
        fi

        if [ -r "$dev/mem_busy_percent" ]; then
            printf "  Memory activity : %s%%\n" \
                "$(cat "$dev/mem_busy_percent")"
        fi

        if [ -r "$dev/boot_vga" ]; then
            printf "  Boot VGA        : %s\n" \
                "$(cat "$dev/boot_vga")"
        fi

        printf "\n  Display connectors:\n"

        find /sys/class/drm -maxdepth 1 \
            -name "$name-*" -print |
        sort | while read -r connector; do
            [ -r "$connector/status" ] || continue
            printf "    %-24s %s\n" \
                "$(basename "$connector")" \
                "$(cat "$connector/status")"
        done

        if [ "$driver" = "amdgpu" ] &&
           [ "${1:-}" = "--sudo" ]; then

            minor=$(cut -d: -f2 "$card/dev")
            debugfile="/sys/kernel/debug/dri/$minor/amdgpu_gem_info"

            printf "\n  AMD process memory allocations:\n"
            sudo cat "$debugfile" 2>/dev/null ||
                echo "  GEM information unavailable."
        fi

        printf "${cyan}└─────────────────────────────────────────${reset}\n"
    done

    printf "\n${green}[GPU 4] NVIDIA VRAM & UTILIZATION${reset}\n"

    if command -v nvidia-smi >/dev/null 2>&1; then
        nvidia-smi

        printf "\nNVIDIA memory summary (MiB):\n"
        nvidia-smi \
            --query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu \
            --format=csv
    else
        echo "nvidia-smi unavailable."
    fi

    printf "\n${green}[GPU 5] OPENGL RENDERER${reset}\n"

    if command -v glxinfo >/dev/null 2>&1; then
        glxinfo -B 2>/dev/null ||
            echo "Cannot access OpenGL display."
    else
        echo "glxinfo unavailable."
    fi

    printf "\n${green}[GPU 6] VULKAN DEVICES${reset}\n"

    if command -v vulkaninfo >/dev/null 2>&1; then
        vulkaninfo --summary 2>/dev/null
    else
        echo "vulkaninfo unavailable."
    fi

    printf "\n${green}[GPU 7] FIRMWARE MEMORY RESERVATIONS${reset}\n"

    if [ "${1:-}" = "--sudo" ]; then
        sudo dmesg |
            grep -Ei 'amdgpu.*(VRAM|GTT|RAM)|stolen memory|DVMT|UMA' |
            tail -40
    else
        echo "Run gfx --sudo for kernel logs and AMD GEM allocations."
    fi

    printf "\n${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"
    echo "VRAM and visible VRAM overlap; do not add them."
    echo "GTT capacity is not guaranteed available physical RAM."
    echo "Boot VGA is not necessarily the active renderer."
    printf "${cyan}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${reset}\n"
}
