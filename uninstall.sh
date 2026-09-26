#!/usr/bin/env bash
# uninstall.sh - Remove the symlinks install.sh created, leaving ~/.claude clean.
#
# Only removes symlinks that point back into this repo. Anything install.sh
# backed up (*.bak.<timestamp>) is left for you to restore manually if wanted.
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

LINK_DIRS=(agents skills hooks lib scripts bin sounds workflows)

echo "Target (Claude Code config dir): $TARGET_DIR"
echo

for dir in "${LINK_DIRS[@]}"; do
    dst="$TARGET_DIR/$dir"
    src="$SOURCE_DIR/$dir"

    if [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ]; then
        rm "$dst"
        echo "  [removed] $dir"
    elif [ -e "$dst" ]; then
        echo "  [skip] $dir exists but isn't a symlink to this repo - left untouched"
    else
        echo "  [skip] $dir not present"
    fi
done

echo
backups=$(find "$TARGET_DIR" -maxdepth 1 -name '*.bak.*' 2>/dev/null || true)
if [ -n "$backups" ]; then
    echo "Backups from install.sh are still here - restore manually if needed:"
    echo "$backups"
fi
