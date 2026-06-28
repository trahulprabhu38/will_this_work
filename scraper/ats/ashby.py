from datetime import datetime

import requests

from . import TIMEOUT, USER_AGENT


def _parse_iso(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def fetch(company: dict):
    token = company["token"]
    url = (
        f"https://api.ashbyhq.com/posting-api/job-board/{token}"
        "?includeCompensation=false"
    )
    resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    data = resp.json()

    jobs = []
    for j in data.get("jobs", []):
        location = j.get("location", "") or ""
        remote = bool(j.get("isRemote") or j.get("remote"))
        description = j.get("descriptionPlain") or j.get("descriptionHtml") or ""
        jobs.append({
            "external_id": str(j.get("id")),
            "company": company["name"],
            "title": j.get("title", "") or "",
            "location": location,
            "url": j.get("jobUrl") or j.get("applyUrl") or "",
            "source": "ashby",
            "remote": remote,
            "employment_type": j.get("employmentType") or "",
            "description": description,
            "posted_at": _parse_iso(j.get("publishedAt")),
        })
    return jobs
