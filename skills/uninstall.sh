#!/usr/bin/env bash
# Remove this repo's skill links from the agents you pick. Options: see install.sh -h.
exec "$(dirname "$0")/install.sh" --uninstall "$@"
