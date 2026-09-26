#!/usr/bin/env bash
# install.sh - Symlink this repo's agents/skills/hooks/etc into ~/.claude
#
# This repo is no longer meant to BE ~/.claude. Clone it anywhere you like
# (its location becomes permanent - the symlinks point back to it) and run
# this script to link its content into Claude Code's config dir without
# touching your machine-local files (settings.json, projects.db, auth, ...).
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

# Directories Claude Code actually reads at runtime. docs/, archive/,
# README.md, .gitignore, and prisma.config.ts are repo-only and stay put.
LINK_DIRS=(agents skills hooks lib scripts bin sounds workflows)

STAMP="$(date +%Y%m%d-%H%M%S 2>/dev/null || echo backup)"

echo "Source (this repo): $SOURCE_DIR"
echo "Target (Claude Code config dir): $TARGET_DIR"
echo

mkdir -p "$TARGET_DIR"

for dir in "${LINK_DIRS[@]}"; do
    src="$SOURCE_DIR/$dir"
    dst="$TARGET_DIR/$dir"

    if [ ! -e "$src" ]; then
        echo "  [skip] $dir (not present in repo)"
        continue
    fi

    if [ -L "$dst" ]; then
        current_target="$(readlink "$dst")"
        if [ "$current_target" = "$src" ]; then
            echo "  [ok]   $dir already linked"
            continue
        fi
        echo "  [relink] $dir was linked elsewhere ($current_target) -> repo"
        rm "$dst"
    elif [ -e "$dst" ]; then
        backup="$dst.bak.$STAMP"
        echo "  [backup] $dir exists and is not a symlink - moving to $(basename "$backup")"
        mv "$dst" "$backup"
    fi

    ln -s "$src" "$dst"
    echo "  [link] $dir -> $src"
done

echo
echo "Done. Run 'bash $TARGET_DIR/scripts/health-check.sh' to verify, then see"
echo "the README's Quick Start for one-time project setup (/memory-bank-initialize, /pm-db init)."
