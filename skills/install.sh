#!/usr/bin/env bash
# Link this repo's skills into the skill folders of the agents you pick.
#
#   ./install.sh                      menu: tick agents, then tick skills
#   ./install.sh -y [-t claude,cursor] no menu: link every skill (default: claude)
#   ./uninstall.sh                    menu: tick agents to clear
#   ./uninstall.sh -y [-t claude]     no menu: clear every agent (or the -t list)
#
# In the menus a tick means "linked when done": unticking removes the link.
# Only symlinks that point into this repo are made or removed; other skills stay.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
TARGETS=(claude cursor agents)
declare -A DIR=([claude]="$HOME/.claude/skills" [cursor]="$HOME/.cursor/skills" [agents]="$HOME/.agents/skills")

mode=install yes= picked=()
while (($#)); do
	case $1 in
	--uninstall) mode=uninstall ;;
	-y | --yes) yes=1 ;;
	-t | --targets)
		IFS=, read -ra picked <<<"${2:?-t needs a list like claude,cursor}"
		shift
		;;
	-h | --help)
		sed -n '2,10s/^# \{0,1\}//p' "$0"
		exit
		;;
	*)
		echo "unknown option: $1 (see -h)" >&2
		exit 2
		;;
	esac
	shift
done
for t in "${picked[@]}"; do
	[[ -v DIR[$t] ]] || {
		echo "unknown agent: $t (known: ${TARGETS[*]})" >&2
		exit 2
	}
done

menu=
if [[ -z $yes && -t 0 && -t 1 ]] && command -v whiptail >/dev/null; then menu=1; fi
[[ -n $yes || -n $menu ]] || echo "No terminal or no whiptail: running as -y." >&2

skills=()
for f in "$ROOT"/*/SKILL.md; do skills+=("$(basename "$(dirname "$f")")"); done

# Print the names of the links in folder $1 that point into this repo, dead ones too.
repo_links() {
	local l
	for l in "$1"/*; do
		if [[ -L $l && $(readlink "$l") == "$ROOT"/* ]]; then basename "$l"; fi
	done
}

# Show a checklist of (tag, label, ON|OFF) triples and print the ticked tags, one per line.
checklist() {
	local title=$1 text=$2 rows=$(($(tput lines) - 8))
	shift 2
	# whiptail draws the menu on stdout and prints the choice on stderr; swap them to capture the choice.
	whiptail --title "$title" --separate-output --checklist "$text" \
		$((rows + 8)) $(($(tput cols) - 4)) "$rows" "$@" 3>&1 1>&2 2>&3
}

# Remove repo links from folder $1 whose names are not in the remaining arguments.
unlink_except() {
	local dir=$1 s
	shift
	local -A keep=()
	for s in "$@"; do keep[$s]=1; done
	while read -r s; do
		[[ -n $s && -z ${keep[$s]:-} ]] || continue
		rm -- "$dir/$s"
		echo "  - $s"
	done < <(repo_links "$dir")
}

# Link each named skill into folder $1, skipping names held by something not from this repo.
link() {
	local dir=$1 s
	shift
	mkdir -p "$dir"
	for s in "$@"; do
		if [[ -L $dir/$s && $(readlink "$dir/$s") == "$ROOT/$s" ]]; then continue; fi
		if [[ -e $dir/$s || -L $dir/$s ]] && ! [[ $(readlink "$dir/$s") == "$ROOT"/* ]]; then
			echo "  ! $s: $dir/$s exists and is not from this repo, skipped" >&2
			continue
		fi
		ln -sfn "$ROOT/$s" "$dir/$s"
		echo "  + $s"
	done
}

# Step 1 picks the agents. A box starts ticked when that agent already holds links into this repo.
untick=()
if [[ ${#picked[@]} -eq 0 ]]; then
	if [[ -n $menu ]]; then
		args=() any=
		for t in "${TARGETS[@]}"; do
			n=$(repo_links "${DIR[$t]}" | wc -l)
			((n)) && any=1
			args+=("$t" "${DIR[$t]/#$HOME/\~}  ($n linked)" "$( ((n)) && echo ON || echo OFF)")
		done
		[[ -n $any || $mode == uninstall ]] || args[2]=ON # fresh install: tick claude only (args[2] is its ON|OFF)
		if [[ $mode == install ]]; then
			text="Ticked agents get the skills. Unticked agents lose this repo's links.\nSpace toggles, Enter confirms, Esc cancels."
		else
			text="Ticked agents lose every link into this repo.\nSpace toggles, Enter confirms, Esc cancels."
		fi
		out=$(checklist "Skills: $mode" "$text" "${args[@]}") || exit 1
		[[ -n $out ]] && mapfile -t picked <<<"$out"
		if [[ $mode == install ]]; then
			for t in "${TARGETS[@]}"; do [[ " ${picked[*]} " == *" $t "* ]] || untick+=("$t"); done
		fi
	elif [[ $mode == install ]]; then
		picked=(claude)
	else
		picked=("${TARGETS[@]}")
	fi
fi

if [[ $mode == uninstall ]]; then
	for t in "${picked[@]}"; do
		echo "$t:"
		unlink_except "${DIR[$t]}"
	done
	exit
fi

# Step 2 picks the skills. A box starts ticked when any picked agent links that skill, or always on a fresh install.
chosen=("${skills[@]}")
if [[ -n $menu && ${#picked[@]} -gt 0 ]]; then
	declare -A linked=()
	for t in "${picked[@]}"; do
		while read -r s; do [[ -n $s ]] && linked[$s]=1; done < <(repo_links "${DIR[$t]}")
	done
	args=()
	for s in "${skills[@]}"; do
		if [[ ${#linked[@]} -eq 0 ]]; then
			args+=("$s" "" ON)
		elif [[ -n ${linked[$s]:-} ]]; then
			args+=("$s" "" ON)
		else
			args+=("$s" "not linked" OFF)
		fi
	done
	out=$(checklist "Skills for: ${picked[*]}" \
		"Ticked skills are linked, unticked ones are removed.\nSpace toggles, Enter confirms, Esc cancels." \
		"${args[@]}") || exit 1
	chosen=()
	[[ -n $out ]] && mapfile -t chosen <<<"$out"
fi

for t in "${picked[@]}"; do
	echo "$t (${DIR[$t]}):"
	unlink_except "${DIR[$t]}" "${chosen[@]}"
	link "${DIR[$t]}" "${chosen[@]}"
done
for t in "${untick[@]}"; do
	[[ -n $(repo_links "${DIR[$t]}") ]] || continue
	echo "$t (${DIR[$t]}), unticked:"
	unlink_except "${DIR[$t]}"
done
