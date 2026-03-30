#!/usr/bin/env bash
# upwork-flow first-run setup.
# Creates directory structure, copies example configs and templates.

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== upwork-flow setup ==="
echo ""

# 1. Copy example configs if not present
for f in config.yaml profile.yaml; do
    if [ ! -f "$f" ]; then
        cp "${f}.example" "$f"
        echo "Created $f from example — edit it with your settings."
    else
        echo "$f already exists, skipping."
    fi
done

echo ""

# 2. Create jobs/ directory structure
JOBS_DIR="$SCRIPT_DIR/jobs"
for dir in responses scraped-applications scraped-descriptions qa-sessions; do
    mkdir -p "$JOBS_DIR/$dir"
done
echo "Created jobs/ directory structure."

# 3. Copy template personal files if not present
declare -A TEMPLATE_MAP=(
    ["persona.md"]="persona.example.md"
    ["writing-style.md"]="writing-style.example.md"
    ["experience-log.md"]="experience-log.example.md"
    ["proposal-guidelines.md"]="proposal-guidelines.example.md"
)

for dest_name in "${!TEMPLATE_MAP[@]}"; do
    src_name="${TEMPLATE_MAP[$dest_name]}"
    if [ ! -f "$JOBS_DIR/$dest_name" ]; then
        cp "templates/$src_name" "$JOBS_DIR/$dest_name"
        echo "Created jobs/$dest_name from template — customize it."
    else
        echo "jobs/$dest_name already exists, skipping."
    fi
done

# 4. Create applied.json if not present
if [ ! -f "$JOBS_DIR/applied.json" ]; then
    echo '{}' > "$JOBS_DIR/applied.json"
    echo "Created jobs/applied.json"
fi

echo ""

# 5. Check dependencies
echo "Checking dependencies..."
if python3 -c "import yaml" 2>/dev/null; then
    echo "  PyYAML: installed"
else
    echo "  PyYAML: NOT FOUND — install with: pip install pyyaml"
fi
if python3 -c "import bs4" 2>/dev/null; then
    echo "  BeautifulSoup4: installed"
else
    echo "  BeautifulSoup4: NOT FOUND — install with: pip install beautifulsoup4"
fi

echo ""

# 6. Print alias instructions
cat <<ALIASES
=== Shell Aliases ===

Add these to your ~/.bashrc or ~/.zshrc:

alias upwork-import='bash $SCRIPT_DIR/scripts/upwork-import.sh'
alias upwork-import-app='bash $SCRIPT_DIR/scripts/upwork-import-app.sh'
alias serve-responses='python3 $SCRIPT_DIR/scripts/serve_responses.py'
alias score-jobs='python3 $SCRIPT_DIR/scripts/score_jobs.py'
alias mark-applied='python3 $SCRIPT_DIR/scripts/mark_applied.py'
alias top-jobs='python3 $SCRIPT_DIR/scripts/top_jobs.py'

ALIASES

# 7. Print skill install instructions
cat <<SKILL
=== Claude Code Skill Installation ===

To install the Claude Code skill, run:

  mkdir -p ~/.claude/skills/upwork
  ln -sf $SCRIPT_DIR/skill/SKILL.md ~/.claude/skills/upwork/SKILL.md

SKILL

echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit config.yaml — set downloads_path for your platform"
echo "  2. Edit profile.yaml — add your skills, domains, and scoring weights"
echo "  3. Customize files in jobs/ — persona, writing style, experience log, guidelines"
echo "  4. Add the shell aliases above to your .bashrc/.zshrc"
echo "  5. Install bookmarklets from scripts/bookmarklet-install.txt into your browser"
echo "  6. (Optional) Install the Claude Code skill for AI-assisted proposals"
