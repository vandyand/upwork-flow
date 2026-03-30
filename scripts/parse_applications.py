#!/usr/bin/env python3
"""Parse Upwork application page HTML files into structured JSON."""

import argparse
import json
import sys
from pathlib import Path

from bs4 import BeautifulSoup

from config_loader import get_applications_dir
DEFAULT_DIR = get_applications_dir()
DEFAULT_OUTPUT = "parsed-applications.json"


def parse_job_details(soup):
    """Extract job detail fields from the 'Job details' card."""
    job = {}

    card = soup.select_one(".fe-job-details")
    if not card:
        return job

    # Title
    title_el = card.select_one("h3.h5")
    if title_el:
        job["title"] = title_el.get_text(strip=True)

    # Job posting link
    link = card.select_one("a[data-test='open-original-posting']")
    if link:
        job["job_url"] = link.get("href", "")

    # Category / skill token
    token = card.select_one(".air3-token")
    if token:
        job["category"] = token.get_text(strip=True)

    # Posted date
    posted = card.select_one("[itemprop='datePosted']")
    if posted:
        job["posted"] = posted.get_text(strip=True)

    # Description (truncated on the page)
    desc = card.select_one(".description")
    if desc:
        # Remove the "more / More/Less about" truncation button before extracting
        for btn in desc.select(".air3-truncation-btn"):
            btn.decompose()
        job["description"] = desc.get_text(strip=True)

    # Sidebar features (experience level, rate/budget, duration, featured, etc.)
    features = card.select(".fe-ui-job-features > li")
    for feat in features:
        label_el = feat.select_one("small")
        label = label_el.get_text(strip=True).lower() if label_el else ""
        strong_el = feat.select_one("strong")
        value = strong_el.get_text(strip=True) if strong_el else ""

        if "experience" in label:
            job["experience_level"] = value
        elif "hourly range" in label:
            job["hourly_range"] = value
        elif label in ("hourly",):
            job["hours_per_week"] = value
        elif "project length" in label or "duration" in label:
            # Prefer the desktop-visible span (d-none d-lg-inline) over mobile
            desktop_span = feat.select_one("strong .d-none.d-lg-inline")
            if desktop_span:
                job["project_length"] = desktop_span.get_text(strip=True)
            else:
                job["project_length"] = value
        elif "budget" in label:
            job["budget"] = value

        # Featured job
        featured_el = feat.select_one("#featured-job")
        if featured_el:
            job["featured"] = True

    job.setdefault("featured", False)

    return job


def parse_terms(soup):
    """Extract proposal terms (hourly or fixed-price)."""
    terms = {}

    # Hourly
    hourly = soup.select_one(".up-fe-proposal-terms-hourly")
    if hourly:
        terms["type"] = "hourly"
        profile_rate = hourly.select_one(".contractors-rate strong")
        if profile_rate:
            terms["profile_rate"] = profile_rate.get_text(strip=True)
        client_budget_div = hourly.select_one(".clients-budget")
        if client_budget_div:
            # Remove tooltip/popper elements before extracting text
            for popper in client_budget_div.select(".air3-popper, .air3-popper-trigger"):
                popper.decompose()
            text = client_budget_div.get_text(strip=True)
            if ":" in text:
                terms["client_budget"] = text.split(":", 1)[1].strip()
        return terms

    # Fixed-price (milestones)
    milestones_card = soup.select_one(".fe-proposal-job-milestones")
    if milestones_card:
        terms["type"] = "fixed_price"
        bid_el = milestones_card.select_one("[data-test='bid-total']")
        if bid_el:
            terms["bid_total_label"] = bid_el.get_text(strip=True)
        return terms

    return terms


def parse_connects(soup):
    """Extract connects cost from the proposal settings card."""
    widget = soup.select_one(".fe-job-proposals-connects-widget")
    if not widget:
        return None
    strong = widget.select_one("strong")
    if strong:
        return strong.get_text(strip=True)
    return None


def parse_additional_details(soup):
    """Extract cover letter label and all additional screening questions."""
    details = {}
    card = soup.select_one(".fe-proposal-additional-details")
    if not card:
        return details

    # Cover letter is always present (empty textarea, we just note it)
    details["has_cover_letter"] = bool(card.select_one("#cover_letter_label"))

    # Additional questions: each is a .form-group inside .fe-proposal-job-questions
    questions_area = card.select_one(".fe-proposal-job-questions")
    questions = []
    if questions_area:
        for group in questions_area.select(".form-group"):
            label_el = group.select_one("label")
            if label_el:
                text = label_el.get_text(strip=True)
                if text:
                    questions.append(text)
    details["questions"] = questions
    return details


def parse_application(html_path):
    """Parse a single application HTML file into structured data."""
    html = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")

    app = {"source_file": html_path.name}

    # Job details
    app.update(parse_job_details(soup))

    # Connects
    connects = parse_connects(soup)
    if connects:
        app["connects_required"] = connects

    # Terms
    terms = parse_terms(soup)
    if terms:
        app["terms"] = terms

    # Additional details (cover letter + questions)
    additional = parse_additional_details(soup)
    app.update(additional)

    return app


def main():
    parser = argparse.ArgumentParser(
        description="Parse Upwork application page HTML files into structured JSON.",
    )
    parser.add_argument(
        "-o", "--output-file", default=None,
        help=f"Output filename resolved against the base directory (-d) (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "-I", "--input-path", type=Path, default=None,
        help="Full path to directory containing application HTML files",
    )
    parser.add_argument(
        "-O", "--output-path", type=Path, default=None,
        help="Full path for the JSON output",
    )
    parser.add_argument(
        "-d", "--dir", type=Path, default=DEFAULT_DIR,
        help=f"Base directory for HTML input and -o filename (default: {DEFAULT_DIR})",
    )
    args = parser.parse_args()

    base_dir = args.dir

    if args.output_path and args.output_file:
        parser.error("use either -O/--output-path or -o/--output-file, not both")

    apps_dir = args.input_path or base_dir

    if args.output_path:
        output_path = args.output_path
    elif args.output_file:
        output_path = base_dir / args.output_file
    else:
        output_path = base_dir / DEFAULT_OUTPUT

    html_files = sorted(apps_dir.glob("*.html"))
    if not html_files:
        print(f"No HTML files found in {apps_dir}")
        sys.exit(1)

    applications = [parse_application(f) for f in html_files]

    output_path.write_text(json.dumps(applications, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Parsed {len(applications)} application(s) -> {output_path}")
    for app in applications:
        q_count = len(app.get("questions", []))
        print(f"  {app['source_file']}: {q_count} question(s)")


if __name__ == "__main__":
    main()
