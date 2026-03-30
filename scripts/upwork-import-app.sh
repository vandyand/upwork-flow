#!/usr/bin/env bash
# Move scraped Upwork application HTML files from Windows Downloads to WSL.
#
# Usage:
#   upwork-import-app           # moves all matching files
#   upwork-import-app --dry-run # show what would be moved

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

# Read downloads_path from config.yaml
DOWNLOADS_DIR=$(python3 -c "
import yaml
with open('$REPO_DIR/config.yaml') as f:
    c = yaml.safe_load(f)
p = c.get('downloads_path', '')
if not p:
    print('ERROR: downloads_path not set in config.yaml', end='')
    exit(1)
import os.path
print(os.path.expanduser(p), end='')
")

if [[ "$DOWNLOADS_DIR" == ERROR:* ]]; then
    echo "$DOWNLOADS_DIR"
    echo "Edit config.yaml and set downloads_path for your platform."
    exit 1
fi

DEST_DIR="$REPO_DIR/jobs/scraped-applications"

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=true
fi

# Find HTML files that are just numeric IDs (job UIDs from the scrape bookmarklet)
# Pattern: digits only, 16-25 chars, .html extension
shopt -s nullglob
files=("$DOWNLOADS_DIR"/[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]*.html)
shopt -u nullglob

if [[ ${#files[@]} -eq 0 ]]; then
    echo "No scraped application files found in $DOWNLOADS_DIR"
    echo "Use the 'Scrape App' bookmarklet on an Upwork application page first."
    exit 0
fi

echo "Found ${#files[@]} application file(s):"
for f in "${files[@]}"; do
    echo "  $(basename "$f")"
done

if $DRY_RUN; then
    echo ""
    echo "[dry-run] Would move to: $DEST_DIR"
    exit 0
fi

echo ""
for f in "${files[@]}"; do
    fname=$(basename "$f")
    dest="$DEST_DIR/$fname"
    mv "$f" "$dest"
    echo "Moved: $fname"
done

echo ""
echo "Done! Files are in $DEST_DIR"
