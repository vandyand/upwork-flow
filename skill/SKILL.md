---
name: upwork
description: Use when importing scraped Upwork applications, generating proposals, filling application forms, scoring jobs, tracking applied status, or any Upwork contracting workflow
---

**Setup required:** This skill requires upwork-flow to be configured. See the repo README at https://github.com/vandyand/upwork-flow

# Upwork Proposal Pipeline

## Overview

End-to-end Upwork proposal workflow: scrape jobs, score them, scrape application pages, run mandatory Q&A, generate honest proposals, fill forms via bookmarklet, and track application status.

## File Structure

```
upwork-flow/          # repo root (your configured location)
├── scripts/
│   ├── bookmarklet-install.txt    # All 3 bookmarklets (Scrape Jobs, Scrape App, Fill App)
│   ├── bookmarklet-fill-app.js    # Source for Fill App bookmarklet
│   ├── bookmarklet-scrape-app.js  # Source for Scrape App bookmarklet
│   ├── bookmarklet.js             # Source for Scrape Jobs bookmarklet
│   ├── parse_job_tiles.py         # Parse scraped job HTML → JSON
│   ├── parse_applications.py      # Parse scraped application HTML
│   ├── score_jobs.py              # Score and rank jobs
│   ├── serve_responses.py         # HTTP server for bookmarklet (port 52839)
│   ├── mark_applied.py            # Track application status
│   ├── upwork-import.sh           # Import job tiles from your configured downloads_path
│   └── upwork-import-app.sh       # Import application HTML from your configured downloads_path
├── jobs/
│   ├── responses/                 # Generated proposal JSONs ({slug}.json)
│   ├── scraped-applications/      # Raw application page HTML
│   ├── scraped-descriptions/      # Parsed job tile JSONs
│   ├── qa-sessions/               # Dated Q&A transcripts
│   ├── applied.json               # Application tracking ledger
│   ├── proposal-guidelines.md     # Hard rules for proposal writing
│   └── experience-log.md          # Verified facts from Q&A sessions
├── profile.yaml                   # Your professional profile and skill tiers
├── jobs/persona.md                # Your agent persona (copy from templates/persona.example.md)
└── jobs/writing-style.md          # Your writing voice guide (copy from templates/writing-style.example.md)
```

## Shell Aliases

```
upwork-import       # Import scraped job tiles from your downloads_path → parse
upwork-import-app   # Import scraped application HTML from your downloads_path
serve-responses     # Start HTTP server on port 52839 for Fill App bookmarklet
score-jobs          # Score and rank all parsed jobs
mark-applied        # Mark a job as applied (mark-applied <slug>)
                    #   --list    Show all applied
                    #   --pending Show responses not yet submitted
```

## Bookmarklets (in browser)

1. **Scrape Jobs** — on search/recommended pages, downloads job tile HTML
2. **Scrape App** — on /apply/ pages, downloads application page HTML as {slug}.html
3. **Fill App** — on /apply/ pages, fetches response JSON from localhost and fills all fields

**IMPORTANT:** Browser shields/security must be disabled on the Upwork page for Fill App to work (it fetches from localhost).

## Response JSON Format

```json
{
  "cover_letter": "...",
  "question_1": "Answer to first question on the page",
  "question_2": "Answer to second question on the page"
}
```

Questions are filled **by position** — `question_1` maps to the first question textarea on the page, `question_2` to the second, etc. Save to `jobs/responses/{slug}.json`.

---

## Triggers and Behaviors

| User says | Action |
|-----------|--------|
| "import jobs" / "pull in jobs" / "new scrapes" | **Job Import Flow** (see below) |
| "triage" / "which should I apply to" / "narrow down" / "pick jobs" | **Job Triage Flow** (see below) |
| "import apps" / "pull in applications" | Run `upwork-import-app`, list what was imported |
| "generate proposal" / "new application" / "run the flow" | Full proposal flow (see below) |
| "score jobs" / "rank jobs" / "top jobs" | Run score_jobs.py, show ranked results |
| "mark applied" / "submitted" | Update applied.json via mark_applied.py |
| "what's pending" / "pending proposals" | Run `mark-applied --pending` |
| "fill app" / "serve responses" | Remind to run `serve-responses &` and use bookmarklet |
| Batch of scraped apps | Import all, then run full flow on each |

---

## Job Import Flow

**Trigger:** "import jobs" / "pull in jobs" / "new scrapes" / user mentions scraped files in Downloads

Imports scraped job tile HTML from your configured downloads_path, parses to JSON, scores and ranks all jobs.

### Steps

1. Run the import script:
```bash
bash scripts/upwork-import.sh
```
2. Note the **filename** of the imported scrape (e.g., `feb16-best-match-1771279613.json`) — this is used to scope triage to just this batch.
3. Run the scorer:
```bash
python3 scripts/score_jobs.py
```
4. Report: how many files imported, how many new job tiles parsed
5. **Immediately triage the fresh scrape** — run the Triage Flow scoped to the just-imported file

---

## Job Triage Flow

**Trigger:** "triage" / "which should I apply to" / "narrow down" / "pick jobs" / "let's apply" / immediately after import

Shows a ranked list of jobs so the user can browse each job page, decide which to apply to, and scrape application pages.

**Philosophy:** The user needs to read actual job pages to make good decisions. This flow gives them a well-organized hit list to work from.

### CRITICAL: Scope to the latest scrape

**Default behavior: ONLY show jobs from the most recently imported scrape file.** Old scrapes contain stale/expired listings.

- After import: read the specific JSON file from `jobs/scraped-descriptions/{filename}.json` (the file that was just imported)
- If the user explicitly asks to see "all jobs" or "everything", then use `ranked-latest.json`
- If there's ambiguity about which scrape, ask the user

### Steps

1. **Load data:**
   - Read the specific scrape file: `jobs/scraped-descriptions/{latest-scrape-filename}.json`
   - Read `jobs/applied.json`

2. **Filter out already-applied jobs:**
   - Match by `opening_uid` — check if `"02" + opening_uid` exists as a key in applied.json
   - Report how many filtered out

3. **Sort by relevance** — use the `scores` field in each job object if available. If not, sort by a quick assessment of fit based on title/description against the user's profile (see `profile.yaml`).

4. **Output a clean ranked list** (all jobs from the scrape, not a fixed 25) with this format:
   ```
   #1 Senior Full-Stack Engineer (Data-Driven SaaS)
      $40-50/hr | 5 min ago | <5 proposals | $3K+ spent, 5.0★
      Job:   https://www.upwork.com/jobs/~02{opening_uid}
      Apply: https://www.upwork.com/nx/proposals/job/~02{opening_uid}/apply/
   ```
   Each entry includes:
   - Rank, title
   - Rate (hourly or fixed), posted time, proposal count, client spend + rating
   - **Job URL** — format: `https://www.upwork.com/jobs/~02{opening_uid}`
   - **Apply URL** — format: `https://www.upwork.com/nx/proposals/job/~02{opening_uid}/apply/`

   **URL construction:** Always use `~02{opening_uid}` (the `02` prefix + the `opening_uid` field). Do NOT use the `url` field from the JSON — it contains referrer params and may be malformed.

5. **Clearly label irrelevant jobs** — if a job is obviously outside the user's skillset (e.g., PCB layout, beverage formulation, 3D sculpture), group them at the bottom under "Not a fit" so the user doesn't waste time.

6. **Remind user of workflow:**
   - Browse job URLs to read full descriptions
   - On ones you like, go to the Apply URL and run the Scrape App bookmarklet
   - Come back and say "import apps" or "generate proposal" to continue

---

## Full Proposal Flow (MANDATORY for every proposal)

This is the core workflow. **Every step is required. Never skip the Q&A.**

### Step 1: Import

If the user scraped new application(s):
```bash
# Import from your configured downloads_path
bash scripts/upwork-import-app.sh
```
Then list what was imported from `jobs/scraped-applications/`.

### Step 2: Extract Job Details & Questions

Run the application parser to extract structured data:
```bash
python3 scripts/parse_applications.py \
  -I jobs/scraped-applications/ \
  -O /tmp/parsed-apps.json
```

Then read the output JSON to find the specific application by `source_file`. The parser extracts:
- `title`, `description` (may be truncated), `category`, `posted`
- `experience_level`, `hourly_range` or `budget`, `hours_per_week`, `project_length`, `featured`
- `terms.type` (hourly/fixed_price), `terms.client_budget` or `terms.bid_total_label`
- `connects_required`
- `questions` (list of question text strings, in page order)

**Do NOT manually grep the HTML** — always use the parser.

### Step 3: Consult Experience Log

Read `jobs/experience-log.md` BEFORE asking questions. If the answer to a question is already recorded there, **do not re-ask it**.

### Step 4: Mandatory Q&A

Use AskUserQuestion to ask about:
- **Relevant experience** for this specific job's requirements (platforms, tools, domains)
- **Comfort level** with any technologies mentioned that aren't in the experience log
- **Interest/commitment** if the job has notable terms (hours, duration, rate)
- **Skip decision** — always offer the option to skip if the job isn't a fit

Frame questions with concrete options based on what you know from the experience log. The goal is to fill gaps, not re-confirm known facts.

**If user says "skip"** — do not generate a proposal. Move to the next job.

### Step 5: Record Q&A

1. **Update experience log** (`jobs/experience-log.md`) with any NEW facts learned
2. **Save Q&A session** to `jobs/qa-sessions/YYYY-MM-DD-{short-descriptor}.md` with:
   - Job title and ID
   - Job summary
   - All questions and answers
   - Any notes about honest framing

### Step 6: Generate Proposal (via Persona Subagent)

**ALWAYS use a subagent to generate proposal content.** Spawn a Task agent with `subagent_type=general-purpose` that writes "as the freelancer" using the persona file. This produces more natural, authentic-sounding content than writing directly.

The subagent prompt should:
1. Instruct the agent to read and internalize `jobs/persona.md` and `jobs/writing-style.md`
2. Provide the full job details (title, description, rate, duration, requirements)
3. Provide the application questions (if any)
4. Provide any relevant Q&A context from this session (e.g., "Confirmed they have used Supabase directly but have no GA4 experience")
5. Request output as a raw JSON object with keys `cover_letter`, `question_1`, `question_2`, etc.
6. Remind the agent to follow the `jobs/proposal-guidelines.md` rules (never fabricate, never oversell, honest framing)

**Example subagent prompt structure:**
```
You are the freelancer described in persona.md. Read the persona file at jobs/persona.md
and the writing style guide at jobs/writing-style.md.
Internalize both completely — you ARE this person.

Then write a cover letter and answers to N application questions for this job:
[job details]

Additional context from Q&A:
[any relevant answers from the mandatory Q&A step]

Output format: Return a JSON object with keys cover_letter, question_1, question_2, etc.
Output ONLY the raw JSON, no markdown code fences.
Write as this person — first person, their voice, their real projects, their honest framing.
Follow the writing style guide closely.
NEVER fabricate experience — if something isn't in the persona file, don't claim it.
```

After the subagent returns, **review the output for hallucinated project details** — the persona agent writes confidently and may invent specific features or project names. Flag anything that looks unverified to the user before saving.

Save the output to `jobs/responses/{slug}.json`.

### Step 7: Confirm

Tell the user the response is ready. Remind them to:
1. Run `serve-responses &` if not already running
2. Use the Fill App bookmarklet on the application page
3. Review before submitting
4. Run `mark-applied {slug}` after submitting

**IMPORTANT:** When processing a batch of applications, start `serve-responses` at the beginning of the session (Step 1) so the user can fill apps as responses are generated without needing to be reminded each time. Run it via:
```bash
python3 scripts/serve_responses.py &
```

---

## Proposal Writing Rules (from jobs/proposal-guidelines.md)

### Hard Rules (NEVER break these)

1. **Never fabricate experience.** If you haven't used a specific platform/tool/language, say so honestly. "I haven't used X directly, but I've built similar systems with Y" is fine. "I use X every day" when you don't is NOT.
2. **Never criticize the client's tech choices.** State your comfort level and offer to discuss approach. Don't tell them their choice is wrong.
3. **Never project personality traits.** Don't say "I'm paranoid about X" or "I'm obsessed with Y" unless the user has explicitly said this about themselves.
4. **Never pad with buzzwords or filler.** Every sentence should contain real information. Shorter is better.
5. **State honest comfort levels.** "I'm comfortable with C#" (true) is different from "I work in C# daily" (false).

### Tone & Style

- Write like a real person, not a template. No corporate fluff.
- Lead with the most relevant, **verified** experience for THIS specific job.
- Be conversational and concise. Shorter is better than longer.
- Focus on what you can do for THEM — how your experience solves their problem.
- If there's a gap, address it honestly and briefly. Clients respect directness.

### Footer

Always end cover letters with a warm lead-in and links as specified in `jobs/proposal-guidelines.md`.

### Philosophy

- **Value first, revenue follows.** The #1 priority is genuinely helping clients solve their problems.
- Only propose for jobs where you can actually deliver value.
- Authenticity builds trust. Trust wins contracts.

### Common Pitfalls

- Don't say "I run X on [platform]" unless user confirmed they use that platform
- Don't assume proficiency from profile — ASK about comfort level
- Don't extrapolate "I've done something similar" into "I do this exact thing"
- Don't add "Happy to discuss on a call" to every letter — only when it adds value
- Don't oversell. Undersell and overdeliver.

---

## Batch Processing

When user scrapes multiple applications at once:

1. Import all at once
2. List them with titles
3. Process each one through the full flow sequentially
4. For Q&A: batch related jobs when possible (e.g., "trading batch") to reduce question fatigue
5. After generating all, summarize what was created and what's pending

---

## Profile & Style References

- **Professional profile:** `profile.yaml` — skill tiers, work history, portfolio links, best-fit job types
- **Writing style guide:** `jobs/writing-style.md` — personal voice, learned from real edits. **Consult this before writing every proposal.** Update it when new edits reveal patterns.

---

## Key Facts

- Port: **52839** (serve_responses.py and Fill App bookmarklet)
- File naming: full URL slug including `02` prefix (e.g., `022021259755194262706`)
- Slug extraction regex: `/\/~([^\/]+)/` (captures everything between `~` and next `/`)
- Downloads path: your configured downloads_path (set in config.yaml)
- Use `python3` not `python`
- `pip install` needs `--break-system-packages` flag on some systems
