#!/usr/bin/env bash
# Move scraped Upwork HTML files from Windows Downloads to WSL and parse them.
#
# Usage:
#   upwork-import           # moves all matching files and parses each
#   upwork-import --dry-run # show what would be moved without doing it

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

DEST_DIR="$REPO_DIR/jobs/scraped-descriptions"
PARSER="$SCRIPT_DIR/parse_job_tiles.py"

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
    DRY_RUN=true
fi

# Find HTML files matching the bookmarklet naming pattern: {label}-{timestamp}.html
# The timestamp is 10 digits at the end before .html
shopt -s nullglob
files=("$DOWNLOADS_DIR"/*-[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].html)
shopt -u nullglob

if [[ ${#files[@]} -eq 0 ]]; then
    echo "No scraped job files found in $DOWNLOADS_DIR"
    echo "Use the bookmarklet on Upwork first, then run this script."
    exit 0
fi

echo "Found ${#files[@]} scraped file(s):"
for f in "${files[@]}"; do
    echo "  $(basename "$f")"
done

if $DRY_RUN; then
    echo ""
    echo "[dry-run] Would move to: $DEST_DIR"
    echo "[dry-run] Would parse each with: $PARSER"
    exit 0
fi

echo ""
for f in "${files[@]}"; do
    fname=$(basename "$f")
    dest="$DEST_DIR/$fname"

    mv "$f" "$dest"
    echo "Moved: $fname"

    # Parse to JSON
    python3 "$PARSER" -I "$dest"
done

echo ""
echo "Done! Files are in $DEST_DIR"
