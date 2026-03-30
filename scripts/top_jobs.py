#!/usr/bin/env python3
"""Show top 25 unapplied jobs sorted by score."""

import json

from config_loader import get_descriptions_dir, get_jobs_dir
RANKED = get_descriptions_dir() / "ranked-latest.json"
APPLIED = get_jobs_dir() / "applied.json"

with open(RANKED) as f:
    jobs = json.load(f)

with open(APPLIED) as f:
    applied = json.load(f)

# Build set of applied opening_uids (applied keys are "02" + opening_uid)
applied_keys = set(applied.keys())

# Filter out applied jobs
remaining = []
for job in jobs:
    key = f"02{job['opening_uid']}"
    if key not in applied_keys:
        remaining.append(job)

# Sort by score descending
remaining.sort(key=lambda j: j.get("scores", {}).get("total", 0), reverse=True)

# Print top 25
for i, job in enumerate(remaining[:25], 1):
    score = job.get("scores", {}).get("total", 0)
    title = job.get("title", "No title")
    rate = job.get("job_type", "N/A")
    posted = job.get("posted", "N/A")
    proposals = job.get("proposals", "N/A")
    client_spend = job.get("client_spent", "N/A")
    client_rating = job.get("client_rating", "N/A")
    uid = job.get("opening_uid", "")
    skills = ", ".join(job.get("skills", []))
    desc = job.get("description", "")[:150]

    print(f"#{i} [{score}] {title}")
    print(f"   {rate} | {posted} | {proposals} | {client_spend}, {client_rating}")
    print(f"   Job:   https://www.upwork.com/jobs/~02{uid}")
    print(f"   Apply: https://www.upwork.com/nx/proposals/job/~02{uid}/apply/")
    print(f"   Skills: {skills}")
    print(f"   Snippet: {desc}...")
    print()
