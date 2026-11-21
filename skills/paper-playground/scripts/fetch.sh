#!/usr/bin/env bash
# Idempotent download helpers. Source this from a playground get_data.sh or
# get_weights.sh, then write one small function per dataset target.
#
#   source "$(dirname "${BASH_SOURCE[0]}")/fetch.sh"
#   fetch "<url>" "$DATA/plot.laz"
#   unpack "$DATA/plot.zip" "$DATA/plot"
#
# fetch writes to a .part file and renames on success, so an interrupted
# download never leaves a truncated file that looks complete.

fetch() {  # fetch <url> <dest>
    if [ -s "$2" ]; then
        echo "  have $(basename "$2")"
        return
    fi
    mkdir -p "$(dirname "$2")"
    echo "  get  $(basename "$2")"
    curl -fL --progress-bar -o "$2.part" "$1"
    mv "$2.part" "$2"
}

unpack() {  # unpack <archive> <destdir>
    if [ -d "$2" ]; then
        echo "  have $(basename "$2")/"
        return
    fi
    echo "  unpack $(basename "$1")"
    mkdir -p "$2"
    case "$1" in
        *.zip)          unzip -q "$1" -d "$2" ;;
        *.tar.gz|*.tgz) tar -xzf "$1" -C "$2" ;;
        *.tar.xz)       tar -xJf "$1" -C "$2" ;;
        *.tar)          tar -xf  "$1" -C "$2" ;;
        *) echo "  unknown archive type: $1"; return 1 ;;
    esac
}

# Print a size table header. Put the license column in, every time: a copyleft
# or non-commercial dataset decides what can ship later.
targets_header() {
    printf '%-14s %8s %8s %-8s %s\n' TARGET DOWNLOAD DISK FORMAT LICENSE
}
