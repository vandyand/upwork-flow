#!/usr/bin/env python3
"""Score and rank Upwork jobs based on profile fit, competition, and pay."""

import json
import re
import sys
from pathlib import Path

from config_loader import load_profile, get_descriptions_dir

# ── Profile: skills, keywords, and weights ──────────────────────────────

def _load_skill_sets():
    """Load skill sets from profile.yaml."""
    profile = load_profile()
    skills = profile.get("skills", {})
    primary = {s.lower() for s in skills.get("primary", [])}
    strong = {s.lower() for s in skills.get("strong", [])}
    comfortable = {s.lower() for s in skills.get("comfortable", [])}
    basic = {s.lower() for s in skills.get("basic", [])}
    all_strong = strong | comfortable | basic
    return primary, all_strong

def _load_domain_keywords():
    """Load domain keywords from profile.yaml."""
    profile = load_profile()
    domains = profile.get("domains", {})
    if isinstance(domains, list):
        return {d.lower(): 2 for d in domains}
    return {k.lower(): v for k, v in domains.items()}

PRIMARY_SKILLS, STRONG_SKILLS = _load_skill_sets()
DOMAIN_KEYWORDS = _load_domain_keywords()

# ── Scoring functions ────────────────────────────────────────────────────

def parse_rate(job):
    """Extract numeric hourly rate or equivalent from job data."""
    job_type = job.get("job_type", "")
    budget = job.get("budget", "")

    # Hourly: extract max rate
    match = re.search(r"\$(\d[\d,.]*)", job_type)
    if "Hourly" in job_type and match:
        # Try to get max of range
        rates = re.findall(r"\$([\d,.]+)", job_type)
        rates = [float(r.replace(",", "")) for r in rates]
        return max(rates) if rates else 0

    # Fixed-price: estimate effective hourly from budget
    if budget:
        amt = re.findall(r"[\d,.]+", budget.replace(",", ""))
        if amt:
            total = float(amt[0])
            # Rough: assume 1 week of work for small, 1 month for large
            if total <= 500:
                return total / 10  # ~10 hrs
            elif total <= 2000:
                return total / 30  # ~30 hrs
            elif total <= 5000:
                return total / 60  # ~60 hrs
            else:
                return total / 100  # ~100 hrs
    return 0


def parse_proposals(job):
    """Extract numeric proposal count."""
    raw = job.get("proposals", "")
    if not raw:
        return 50  # assume high if unknown
    # Handle ranges like "5 to 10", "10 to 15", "15 to 20", "20 to 50", "50+"
    if "50+" in raw or "50 +" in raw:
        return 75
    nums = re.findall(r"\d+", raw)
    if nums:
        return max(int(n) for n in nums)
    return 50


def parse_spending(job):
    """Extract client spending as a number."""
    raw = job.get("client_spent", "")
    if not raw:
        return 0
    raw = raw.upper().replace(",", "").replace("$", "")
    multiplier = 1
    if "M" in raw:
        multiplier = 1_000_000
    elif "K" in raw:
        multiplier = 1_000
    nums = re.findall(r"[\d.]+", raw)
    if nums:
        return float(nums[0]) * multiplier
    return 0


def score_skill_match(job):
    """Score 0-30 based on skill overlap with profile."""
    skills = {s.lower() for s in job.get("skills", [])}
    title = job.get("title", "").lower()
    desc = job.get("description", "").lower()
    text = f"{title} {desc}"

    score = 0

    # Skill tag matches
    primary_hits = skills & PRIMARY_SKILLS
    strong_hits = skills & STRONG_SKILLS
    score += len(primary_hits) * 3  # up to ~15
    score += len(strong_hits) * 1.5  # up to ~10

    # Domain keyword matches in title/description
    for keyword, weight in DOMAIN_KEYWORDS.items():
        if keyword in text:
            score += weight

    return min(score, 30)  # cap at 30


def score_competition(proposals):
    """Score 0-25 based on number of proposals (lower = better)."""
    if proposals <= 5:
        return 25
    elif proposals <= 10:
        return 20
    elif proposals <= 15:
        return 15
    elif proposals <= 20:
        return 10
    elif proposals <= 50:
        return 5
    else:
        return 0


def score_pay(rate):
    """Score 0-20 based on effective hourly rate."""
    if rate >= 100:
        return 20
    elif rate >= 75:
        return 17
    elif rate >= 50:
        return 14
    elif rate >= 40:
        return 11
    elif rate >= 30:
        return 8
    elif rate >= 20:
        return 5
    elif rate >= 10:
        return 2
    else:
        return 0


def score_client(job):
    """Score 0-15 based on client quality (spending, rating, verification)."""
    score = 0

    # Payment verified
    if "verified" in job.get("client_payment_verified", "").lower():
        score += 3

    # Client spending
    spent = parse_spending(job)
    if spent >= 100_000:
        score += 5
    elif spent >= 10_000:
        score += 4
    elif spent >= 1_000:
        score += 3
    elif spent >= 100:
        score += 2
    elif spent > 0:
        score += 1

    # Client rating
    rating_text = job.get("client_rating", "")
    rating_match = re.search(r"([\d.]+)\s*out of", rating_text)
    if rating_match:
        rating = float(rating_match.group(1))
        if rating >= 4.8:
            score += 5
        elif rating >= 4.5:
            score += 4
        elif rating >= 4.0:
            score += 3
        elif rating >= 3.0:
            score += 2
    # No rating (new client) - slight penalty, but not fatal
    elif not rating_text:
        score += 1

    return min(score, 15)


def score_recency(job):
    """Score 0-10 based on how recently posted."""
    posted = job.get("posted", "").lower()
    if "minute" in posted or "hour" in posted and "24" not in posted:
        return 10
    elif "yesterday" in posted or ("hour" in posted):
        return 7
    elif "day" in posted:
        nums = re.findall(r"\d+", posted)
        days = int(nums[0]) if nums else 3
        if days <= 2:
            return 5
        elif days <= 5:
            return 3
        else:
            return 1
    elif "week" in posted:
        return 0
    return 5  # unknown


def score_job(job):
    """Compute total score (0-100) for a job."""
    rate = parse_rate(job)
    proposals = parse_proposals(job)

    skill_score = score_skill_match(job)
    comp_score = score_competition(proposals)
    pay_score = score_pay(rate)
    client_score = score_client(job)
    recency_score = score_recency(job)

    total = skill_score + comp_score + pay_score + client_score + recency_score

    return {
        "total": round(total, 1),
        "skill_match": round(skill_score, 1),
        "competition": comp_score,
        "pay": pay_score,
        "client_quality": client_score,
        "recency": recency_score,
        "effective_rate": round(rate, 2),
        "proposal_count": proposals,
    }


# ── Main ─────────────────────────────────────────────────────────────────

def main():
    json_dir = get_descriptions_dir()

    # Accept specific files or default to today's scrapes
    if len(sys.argv) > 1:
        files = [Path(f) if "/" in f else json_dir / f for f in sys.argv[1:]]
    else:
        # All JSON files in directory
        files = sorted(json_dir.glob("*.json"))

    all_jobs = []
    for f in files:
        if not f.exists():
            print(f"Warning: {f} not found, skipping", file=sys.stderr)
            continue
        jobs = json.loads(f.read_text())
        for job in jobs:
            job["_source_file"] = f.name
        all_jobs.extend(jobs)

    # Deduplicate by opening_uid
    seen = set()
    unique_jobs = []
    for job in all_jobs:
        uid = job.get("opening_uid", "")
        if uid and uid in seen:
            continue
        if uid:
            seen.add(uid)
        unique_jobs.append(job)

    # Score and rank
    scored = []
    for job in unique_jobs:
        scores = score_job(job)
        scored.append({**job, "_scores": scores})

    scored.sort(key=lambda j: j["_scores"]["total"], reverse=True)

    # Output top results
    print(f"\n{'='*80}")
    print(f"UPWORK JOB ANALYSIS — {len(scored)} unique jobs from {len(files)} file(s)")
    print(f"{'='*80}\n")

    for i, job in enumerate(scored[:25], 1):
        s = job["_scores"]
        title = job.get("title", "?")[:70]
        print(f"#{i:2d} [{s['total']:5.1f}/100]  {title}")
        print(f"    Skill:{s['skill_match']:4.0f}/30  Comp:{s['competition']:3d}/25  "
              f"Pay:{s['pay']:3d}/20  Client:{s['client_quality']:3d}/15  "
              f"Fresh:{s['recency']:3d}/10")
        print(f"    Rate: ~${s['effective_rate']:.0f}/hr  |  Proposals: {s['proposal_count']}  "
              f"|  {job.get('job_type', '?')}  |  {job.get('client_spent', '?')} spent")
        if job.get("apply_url"):
            print(f"    Apply: {job['apply_url']}")
        print()

    # Also write full ranked JSON
    output_path = json_dir / "ranked-latest.json"
    output_data = []
    for job in scored:
        out = {k: v for k, v in job.items() if not k.startswith("_")}
        out["scores"] = job["_scores"]
        out["source_file"] = job.get("_source_file", "")
        output_data.append(out)
    output_path.write_text(json.dumps(output_data, indent=2, ensure_ascii=False))
    print(f"\nFull ranked results written to: {output_path}")


if __name__ == "__main__":
    main()
