#!/usr/bin/env python3
"""Mark a job as applied in the tracking file.

Usage:
    mark-applied 022021259755194262706     # mark by slug
    mark-applied --list                    # show all applied jobs
    mark-applied --pending                 # show jobs with responses but not yet applied
"""

import json
import sys
from datetime import date
from pathlib import Path

from config_loader import get_jobs_dir, get_responses_dir, get_descriptions_dir
APPLIED_FILE = get_jobs_dir() / "applied.json"
RESPONSES_DIR = get_responses_dir()
DESCRIPTIONS_DIR = get_descriptions_dir()


def load_applied():
    if APPLIED_FILE.exists():
        return json.loads(APPLIED_FILE.read_text())
    return {}


def save_applied(data):
    APPLIED_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def find_title(slug):
    """Try to find job title from scraped descriptions."""
    uid = slug.lstrip("0")  # strip leading zeros for matching
    for f in DESCRIPTIONS_DIR.glob("*.json"):
        if "ranked" in f.name:
            continue
        try:
            jobs = json.loads(f.read_text())
            for j in jobs:
                if j.get("opening_uid", "") == uid or f"02{j.get('opening_uid', '')}" == slug:
                    return j.get("title", "Unknown")
        except Exception:
            continue
    return "Unknown"


def main():
    if len(sys.argv) < 2:
        print("Usage: mark-applied <slug> | --list | --pending")
        sys.exit(1)

    if sys.argv[1] == "--list":
        applied = load_applied()
        if not applied:
            print("No jobs marked as applied yet.")
            return
        print(f"\n{'Slug':<25} {'Date':<12} {'Status':<10} Title")
        print("-" * 90)
        for slug, info in sorted(applied.items(), key=lambda x: x[1].get("applied", "")):
            title = info.get("title", "Unknown")[:45]
            print(f"{slug:<25} {info.get('applied', '?'):<12} {info.get('status', '?'):<10} {title}")
        print(f"\nTotal: {len(applied)} applications")
        return

    if sys.argv[1] == "--pending":
        applied = load_applied()
        pending = []
        for f in RESPONSES_DIR.glob("*.json"):
            if f.stem == "test":
                continue
            slug = f.stem
            if slug not in applied:
                pending.append(slug)
        if not pending:
            print("All response files have been marked as applied!")
            return
        print(f"\nJobs with responses but NOT yet applied ({len(pending)}):")
        for slug in sorted(pending):
            title = find_title(slug)
            print(f"  {slug}  {title}")
        return

    slug = sys.argv[1]
    applied = load_applied()
    if slug in applied:
        print(f"Already marked as applied: {slug}")
        return

    title = find_title(slug)
    applied[slug] = {
        "title": title,
        "applied": str(date.today()),
        "status": "applied",
    }
    save_applied(applied)
    print(f"Marked as applied: {slug} — {title}")


if __name__ == "__main__":
    main()
