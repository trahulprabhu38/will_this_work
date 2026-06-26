from datetime import datetime, timezone

import requests

from . import TIMEOUT, USER_AGENT


def _parse_iso(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def fetch(company: dict):
    token = company["token"]
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
    resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    data = resp.json()

    jobs = []
    for j in data.get("jobs", []):
        location = (j.get("location") or {}).get("name", "") or ""
        posted = j.get("updated_at") or j.get("first_published")
        jobs.append({
            "external_id": str(j.get("id")),
            "company": company["name"],
            "title": j.get("title", "") or "",
            "location": location,
            "url": j.get("absolute_url", ""),
            "source": "greenhouse",
            "remote": "remote" in location.lower(),
            "description": j.get("content", "") or "",
            "posted_at": _parse_iso(posted),
        })
    return jobs
