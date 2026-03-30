"""Shared config loader for upwork-flow scripts.

All scripts import load_config() and/or load_profile() from here.
Config files live at the repo root (one level above scripts/).
"""

import yaml
from pathlib import Path


def _find_root():
    """Find the repo root by walking up from this file to locate config.yaml."""
    d = Path(__file__).resolve().parent
    while d != d.parent:
        if (d / "config.yaml").exists():
            return d
        d = d.parent
    raise FileNotFoundError(
        "config.yaml not found. Run setup.sh first, then edit config.yaml."
    )


def _repo_root():
    """Return the repo root directory (parent of scripts/)."""
    return Path(__file__).resolve().parent.parent


def load_config():
    """Load config.yaml from the repo root."""
    root = _find_root()
    with open(root / "config.yaml") as f:
        cfg = yaml.safe_load(f) or {}
    cfg["base_dir"] = root
    cfg["jobs_dir"] = root / "jobs"
    return cfg


def load_profile():
    """Load profile.yaml from the repo root."""
    root = _find_root()
    profile_path = root / "profile.yaml"
    if not profile_path.exists():
        raise FileNotFoundError(
            "profile.yaml not found. Run setup.sh first, then edit profile.yaml."
        )
    with open(profile_path) as f:
        return yaml.safe_load(f) or {}


def get_jobs_dir():
    """Return the jobs/ directory path."""
    return _repo_root() / "jobs"


def get_responses_dir():
    """Return the jobs/responses/ directory path."""
    return get_jobs_dir() / "responses"


def get_descriptions_dir():
    """Return the jobs/scraped-descriptions/ directory path."""
    return get_jobs_dir() / "scraped-descriptions"


def get_applications_dir():
    """Return the jobs/scraped-applications/ directory path."""
    return get_jobs_dir() / "scraped-applications"
