#!/usr/bin/env python3
"""Parse Upwork job tile HTML into structured JSON."""

import argparse
import json
from pathlib import Path

from bs4 import BeautifulSoup

from config_loader import get_descriptions_dir
DEFAULT_DIR = get_descriptions_dir()


UPWORK_BASE = "https://www.upwork.com"


def _build_urls(opening_uid):
    """Build job page and apply URLs from an opening UID."""
    if not opening_uid:
        return {}
    return {
        "job_url": f"{UPWORK_BASE}/jobs/~02{opening_uid}",
        "apply_url": f"{UPWORK_BASE}/nx/proposals/job/~02{opening_uid}/apply/",
    }


def parse_job_tile(section):
    """Extract structured data from a recommended-jobs-page <section> tile."""
    job = {}

    # Title and URL
    title_link = section.select_one("h3.job-tile-title a")
    if title_link:
        job["title"] = title_link.get_text(strip=True)
        job["url"] = title_link.get("href", "")

    # Opening UID
    job["opening_uid"] = section.get("data-ev-opening_uid", "")

    # Constructed URLs
    job.update(_build_urls(job["opening_uid"]))

    # Featured
    job["featured"] = section.get("data-ev-featured") == "true"

    # Posted time
    posted = section.select_one("[data-test='posted-on']")
    if posted:
        job["posted"] = posted.get_text(strip=True)

    # Job type (e.g. "Fixed-price" or "Hourly: $25-$35")
    job_type = section.select_one("[data-test='job-type']")
    if job_type:
        job["job_type"] = job_type.get_text(strip=True)

    # Contractor tier / experience level
    tier = section.select_one("[data-test='contractor-tier']")
    if tier:
        job["experience_level"] = tier.get_text(strip=True)

    # Budget (fixed-price jobs)
    budget = section.select_one("[data-test='budget']")
    if budget:
        job["budget"] = budget.get_text(strip=True)

    # Duration (hourly jobs)
    duration = section.select_one("[data-test='duration']")
    if duration:
        job["duration"] = duration.get_text(strip=True)

    # Location requirement
    location_req = section.select_one("[data-test='location-requirement']")
    if location_req:
        job["location_requirement"] = location_req.get_text(strip=True)

    # Description
    desc = section.select_one("[data-test='job-description-text']")
    if desc:
        job["description"] = desc.get_text(strip=True)

    # Skills
    skills = section.select("[data-test='attr-item']")
    if skills:
        job["skills"] = [s.get_text(strip=True) for s in skills]

    # Client info
    payment_status = section.select_one("[data-test='payment-verification-status']")
    if payment_status:
        job["client_payment_verified"] = payment_status.get_text(strip=True)

    # Client rating
    rating_sr = section.select_one(".air3-rating .sr-only")
    if rating_sr:
        text = rating_sr.get_text(strip=True)
        if "out of" in text:
            job["client_rating"] = text

    # Client spending
    spending = section.select_one("[data-test='formatted-amount']")
    if spending:
        job["client_spent"] = spending.get_text(strip=True)

    # Client country
    country = section.select_one("[data-test='client-country']")
    if country:
        job["client_country"] = country.get_text(strip=True)

    # Proposals
    proposals = section.select_one("[data-test='proposals']")
    if proposals:
        job["proposals"] = proposals.get_text(strip=True)

    return job


def parse_search_job_tile(article):
    """Extract structured data from a search-results-page <article> tile."""
    job = {}

    # Title and URL
    title_link = article.select_one(".job-tile-title a")
    if title_link:
        job["title"] = title_link.get_text(strip=True)
        job["url"] = title_link.get("href", "")

    # Opening UID (search page uses data-ev-job-uid on the article)
    job["opening_uid"] = article.get("data-ev-job-uid", "")

    # Constructed URLs
    job.update(_build_urls(job["opening_uid"]))

    # Featured
    job["featured"] = article.get("data-ev-premium") == "true"

    # Posted time – last <span> inside the date element holds the relative time
    posted = article.select_one("[data-test='job-pubilshed-date']")
    if posted:
        spans = posted.select("span")
        job["posted"] = spans[-1].get_text(strip=True) if spans else posted.get_text(strip=True)

    # Job type
    job_type = article.select_one("[data-test='job-type-label'] strong")
    if job_type:
        job["job_type"] = job_type.get_text(strip=True)

    # Experience level
    exp = article.select_one("[data-test='experience-level'] strong")
    if exp:
        job["experience_level"] = exp.get_text(strip=True)

    # Budget (fixed-price jobs) – second <strong> holds the value
    budget_li = article.select_one("[data-test='is-fixed-price']")
    if budget_li:
        strongs = budget_li.select("strong")
        job["budget"] = strongs[-1].get_text(strip=True) if strongs else budget_li.get_text(strip=True)

    # Duration – second <strong> holds the value
    duration_li = article.select_one("[data-test='duration-label']")
    if duration_li:
        strongs = duration_li.select("strong")
        job["duration"] = strongs[-1].get_text(strip=True) if strongs else duration_li.get_text(strip=True)

    # Description
    desc_container = article.select_one("[data-test~='JobDescription']")
    if desc_container:
        desc_p = desc_container.select_one("p")
        if desc_p:
            job["description"] = desc_p.get_text(strip=True)

    # Skills (search page uses data-test="token" buttons)
    tokens = article.select("[data-test='token']")
    if tokens:
        job["skills"] = [t.get_text(strip=True) for t in tokens]

    # Client payment verification
    payment = article.select_one("[data-test='payment-verified']")
    if payment:
        # Strip sr-only "Verified"/"Unverified" prefix
        badge = payment.select_one(".air3-badge-tagline")
        if badge:
            # Remove sr-only children before extracting text
            for sr in badge.select(".sr-only"):
                sr.decompose()
            job["client_payment_verified"] = badge.get_text(strip=True)

    # Client rating
    rating_sr = article.select_one(".air3-rating .sr-only")
    if rating_sr:
        text = rating_sr.get_text(strip=True)
        if "out of" in text:
            job["client_rating"] = text

    # Client spending – <strong> inside the total-spent badge
    spent = article.select_one("[data-test='total-spent'] strong")
    if spent:
        job["client_spent"] = spent.get_text(strip=True)

    # Client country – text inside .rr-mask, minus the sr-only "Location" child
    location = article.select_one("[data-test='location']")
    if location:
        mask = location.select_one(".rr-mask")
        if mask:
            for sr in mask.select(".sr-only"):
                sr.decompose()
            job["client_country"] = mask.get_text(strip=True)

    # Proposals – <strong> inside the proposals-tier element
    proposals = article.select_one("[data-test='proposals-tier'] strong")
    if proposals:
        job["proposals"] = proposals.get_text(strip=True)

    return job


def main():
    parser = argparse.ArgumentParser(
        description="Parse Upwork job tile HTML into structured JSON.",
    )
    parser.add_argument(
        "-i", "--input-file", default=None,
        help="Input filename resolved against the base directory (-d)",
    )
    parser.add_argument(
        "-o", "--output-file", default=None,
        help="Output filename resolved against the base directory (-d)",
    )
    parser.add_argument(
        "-I", "--input-path", type=Path, default=None,
        help="Full path to the HTML file to parse",
    )
    parser.add_argument(
        "-O", "--output-path", type=Path, default=None,
        help="Full path for the JSON output",
    )
    parser.add_argument(
        "-d", "--dir", type=Path, default=DEFAULT_DIR,
        help=f"Base directory for -i/-o filenames (default: {DEFAULT_DIR})",
    )
    args = parser.parse_args()

    base_dir = args.dir

    if args.input_path and args.input_file:
        parser.error("use either -I/--input-path or -i/--input-file, not both")
    if args.output_path and args.output_file:
        parser.error("use either -O/--output-path or -o/--output-file, not both")

    if args.input_path:
        html_path = args.input_path
    elif args.input_file:
        html_path = base_dir / args.input_file
    else:
        parser.error("provide an input file via -i/--input-file or -I/--input-path")

    if args.output_path:
        output_path = args.output_path
    elif args.output_file:
        output_path = base_dir / args.output_file
    else:
        output_path = html_path.with_suffix(".json")

    html = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")

    # Detect format: recommended-jobs pages use <section>, search pages use <article>
    sections = soup.select("section.air3-card-section")
    articles = soup.select("article.job-tile")

    if sections:
        # Filter out skeleton/placeholder sections (no opening UID)
        real = [s for s in sections if s.get("data-ev-opening_uid")]
        jobs = [parse_job_tile(s) for s in real]
    elif articles:
        real = [a for a in articles if a.get("data-ev-job-uid")]
        jobs = [parse_search_job_tile(a) for a in real]
    else:
        jobs = []

    output_path.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Parsed {len(jobs)} job tiles -> {output_path}")


if __name__ == "__main__":
    main()
