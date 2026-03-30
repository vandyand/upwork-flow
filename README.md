# upwork-flow

End-to-end Upwork proposal pipeline. Scrape jobs from Upwork, parse and score them against your profile, generate AI-assisted proposals via Claude Code, fill application forms with a bookmarklet, and track your applications.

## How It Works

```
Browser (Upwork)          CLI (Terminal)              Claude Code (AI)
─────────────────         ──────────────              ────────────────
1. Search jobs     ──►    2. upwork-import     ──►
   [Scrape Jobs]          3. score-jobs
                          4. Browse ranked list

5. Open apply URL  ──►    6. upwork-import-app  ──►   7. Generate proposal
   [Scrape App]                                          (Q&A + persona)

                          8. serve-responses    ──►
9. [Fill App]      ◄──       (serves JSON)
10. Review & submit

                          11. mark-applied
```

Three browser bookmarklets handle the Upwork side. Python scripts handle parsing, scoring, and serving. Claude Code (optional) handles AI-assisted proposal generation.

## Prerequisites

- **Python 3.10+** with pip
- **PyYAML**: `pip install pyyaml`
- **BeautifulSoup4**: `pip install beautifulsoup4`
- **Brave or Chrome** browser (for bookmarklets)
- **Claude Code** (optional, for AI-assisted proposal generation)

## Quick Start

```bash
# Clone the repo
git clone https://github.com/vandyand/upwork-flow.git
cd upwork-flow

# Run setup (creates directories, copies example configs)
bash setup.sh

# Edit your configuration
nano config.yaml      # Set downloads_path for your platform
nano profile.yaml     # Add your skills and domains

# Customize your persona files
nano jobs/persona.md
nano jobs/writing-style.md
nano jobs/experience-log.md
nano jobs/proposal-guidelines.md

# Add shell aliases (setup.sh prints these — copy to your .bashrc/.zshrc)
# Install bookmarklets (see Bookmarklet Setup below)
```

## Configuration

### config.yaml

Controls operational settings — where files live and what port the server uses.

| Key | Description | Example |
|-----|-------------|---------|
| `downloads_path` | Where your browser saves files | `/mnt/c/Users/you/Downloads` (WSL) or `~/Downloads` (Linux/macOS) |
| `port` | HTTP server port for Fill App bookmarklet | `52839` (default) |

**Platform-specific downloads_path:**

```yaml
# WSL (Windows Subsystem for Linux):
downloads_path: /mnt/c/Users/YOUR_WINDOWS_USERNAME/Downloads

# Linux:
downloads_path: ~/Downloads

# macOS:
downloads_path: ~/Downloads
```

### profile.yaml

Defines your professional profile. Drives the job scoring algorithm.

**Skill tiers** — rate your skills by how comfortable you are:
- `primary`: daily drivers, highest match weight
- `strong`: very comfortable, good match weight
- `comfortable`: can deliver, moderate weight
- `basic`: familiar, low weight

**Domains** — keywords that boost job relevance when found in titles/descriptions. Format: `keyword: weight` where weight is 1-3.

**Weights** — how much each scoring component matters (must sum to 100):
- `skill_match`: How well the job matches your skills (default: 30)
- `competition`: Fewer proposals = higher score (default: 25)
- `pay`: Estimated hourly rate (default: 20)
- `client_quality`: Client spending, rating, payment verification (default: 15)
- `recency`: How recently posted (default: 10)

## Bookmarklet Setup

Bookmarklets are small JavaScript snippets saved as browser bookmarks. They run on Upwork pages to scrape data and fill forms.

### Installation

1. Open `scripts/bookmarklet-install.txt`
2. For each bookmarklet (Scrape Jobs, Scrape App, Fill App):
   - Create a new bookmark in your browser's bookmarks bar
   - Name it (e.g., "Scrape Jobs")
   - Paste the `javascript:void(...)` code as the URL
3. **Important (Brave browser):** Disable Brave Shields on Upwork pages for the Fill App bookmarklet to work — it fetches from localhost, which Shields blocks.

### What each bookmarklet does

| Bookmarklet | Use on | What it does |
|------------|--------|--------------|
| **Scrape Jobs** | Search or recommended jobs pages | Extracts all job tiles, prompts for a label, downloads as `{label}-{timestamp}.html` |
| **Scrape App** | Application pages (`/apply/`) | Extracts the application form, downloads as `{jobSlug}.html` |
| **Fill App** | Application pages (`/apply/`) | Fetches your generated proposal from localhost and fills all form fields |

## Workflow Guide

### 1. Import and Score Jobs

```bash
# On Upwork: browse search/recommended pages, click "Scrape Jobs" bookmarklet
# The HTML file downloads to your browser's Downloads folder

# Import and parse the scraped files
upwork-import

# Score and rank all jobs against your profile
score-jobs
```

### 2. Triage Jobs

```bash
# View top unapplied jobs
top-jobs
```

This shows ranked jobs with links. Open job URLs to read full descriptions. For jobs you want to apply to, open the Apply URL and run the **Scrape App** bookmarklet.

### 3. Generate Proposals

```bash
# Import scraped application pages
upwork-import-app
```

If using Claude Code with the skill installed, tell it to "generate proposal" or "run the flow" — it will:
1. Parse the application page to extract job details and questions
2. Check your experience log for known answers
3. Ask you clarifying questions via Q&A
4. Generate a proposal using your persona and writing style
5. Save the response JSON to `jobs/responses/{slug}.json`

Without Claude Code, manually create `jobs/responses/{slug}.json`:
```json
{
  "cover_letter": "Your cover letter text...",
  "question_1": "Answer to first question",
  "question_2": "Answer to second question"
}
```

### 4. Fill and Submit

```bash
# Start the response server (keep running in background)
serve-responses &

# On Upwork: go to the application page, click "Fill App" bookmarklet
# All fields auto-fill from your generated JSON
# Review, adjust, submit!
```

### 5. Track Applications

```bash
# Mark a job as applied
mark-applied 022021259755194262706

# See all applied jobs
mark-applied --list

# See responses not yet submitted
mark-applied --pending
```

## Claude Code Skill

The skill automates the AI-assisted parts of the workflow — parsing applications, running Q&A, generating proposals via a persona subagent.

### Installation

```bash
# Symlink (recommended — stays up to date with repo)
mkdir -p ~/.claude/skills/upwork
ln -sf $(pwd)/skill/SKILL.md ~/.claude/skills/upwork/SKILL.md
```

### How it works

The skill triggers on keywords like "import jobs", "triage", "generate proposal", "mark applied", etc. It:

1. **Reads your persona** (`jobs/persona.md`) and **writing style** (`jobs/writing-style.md`) to write proposals in your voice
2. **Spawns a persona subagent** that internalizes your identity and produces natural-sounding proposals
3. **Runs mandatory Q&A** before every proposal to verify experience claims
4. **Updates your experience log** with new facts from each session
5. **Reviews generated content** for hallucinated claims before saving

### Customizing your persona

The more specific your `persona.md` and `writing-style.md` are, the better the proposals will sound. Key tips:

- **persona.md**: Include real project examples, specific technologies used, honest framing of gaps
- **writing-style.md**: Update after every proposal edit session — note what you changed and why
- **experience-log.md**: Grows over time as you answer Q&A questions — reduces repeat questions
- **proposal-guidelines.md**: Add rules as you discover what works (e.g., "never use em dashes")

## Shell Aliases

| Alias | What it does |
|-------|--------------|
| `upwork-import` | Move scraped job HTML from Downloads, parse to JSON |
| `upwork-import-app` | Move scraped application HTML from Downloads |
| `serve-responses` | Start HTTP server on configured port for Fill App |
| `score-jobs` | Score and rank all parsed jobs using your profile |
| `mark-applied` | Track application status (`--list`, `--pending`) |
| `top-jobs` | Show top 25 unapplied jobs by score |

## File Structure

```
upwork-flow/
├── config.yaml.example          # Operational settings template
├── profile.yaml.example         # Professional profile template
├── config.yaml                  # Your config (gitignored)
├── profile.yaml                 # Your profile (gitignored)
├── setup.sh                     # First-run setup script
├── scripts/
│   ├── config_loader.py         # Shared config reader (used by all scripts)
│   ├── bookmarklet.js           # Scrape Jobs source
│   ├── bookmarklet-scrape-app.js # Scrape App source
│   ├── bookmarklet-fill-app.js  # Fill App source
│   ├── bookmarklet-install.txt  # Minified bookmarklets for browser
│   ├── parse_job_tiles.py       # HTML → JSON (job tiles)
│   ├── parse_applications.py    # HTML → JSON (application pages)
│   ├── score_jobs.py            # Score/rank jobs from profile.yaml
│   ├── serve_responses.py       # HTTP server for Fill App
│   ├── mark_applied.py          # Application tracking
│   ├── top_jobs.py              # Top unapplied jobs display
│   ├── upwork-import.sh         # Import job tiles from Downloads
│   └── upwork-import-app.sh     # Import applications from Downloads
├── templates/                   # Example files copied to jobs/ by setup.sh
│   ├── persona.example.md
│   ├── writing-style.example.md
│   ├── experience-log.example.md
│   └── proposal-guidelines.example.md
├── skill/
│   └── SKILL.md                 # Claude Code skill definition
├── jobs/                        # Your data (gitignored, created by setup.sh)
│   ├── responses/               # Generated proposal JSONs
│   ├── scraped-applications/    # Raw application HTML
│   ├── scraped-descriptions/    # Parsed job JSONs + ranked-latest.json
│   ├── qa-sessions/             # Q&A transcripts
│   ├── applied.json             # Application tracking ledger
│   ├── persona.md               # Your professional persona
│   ├── writing-style.md         # Your writing voice guide
│   ├── experience-log.md        # Verified experience facts
│   └── proposal-guidelines.md   # Proposal rules and footer
├── LICENSE                      # MIT
└── .gitignore
```

## Changing the Port

The default port is `52839`. If you need to change it:

1. Edit `config.yaml` — change `port: 52839` to your new port
2. Edit `scripts/bookmarklet-fill-app.js` — change `localhost:52839` to your new port
3. Regenerate the minified bookmarklet in `scripts/bookmarklet-install.txt`:
   ```bash
   # Quick sed replacement
   sed -i 's/localhost:52839/localhost:YOUR_PORT/g' scripts/bookmarklet-install.txt
   ```
4. Update the Fill App bookmark in your browser with the new minified code

## License

MIT
