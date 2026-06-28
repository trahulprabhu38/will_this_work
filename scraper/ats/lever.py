from datetime import datetime, timezone

import requests

from . import TIMEOUT, USER_AGENT


def _parse_epoch_ms(value):
    if not value:
        return None
    try:
        return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)
    except (ValueError, TypeError, OSError):
        return None


def fetch(company: dict):
    token = company["token"]
    url = f"https://api.lever.co/v0/postings/{token}?mode=json"
    resp = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT})
    resp.raise_for_status()
    data = resp.json()

    jobs = []
    for j in data:
        cats = j.get("categories", {}) or {}
        location = cats.get("location", "") or ""
        workplace = (j.get("workplaceType") or "").lower()
        remote = workplace == "remote" or "remote" in location.lower()
        description = j.get("descriptionPlain") or j.get("description", "") or ""
        jobs.append({
            "external_id": str(j.get("id")),
            "company": company["name"],
            "title": j.get("text", "") or "",
            "location": location,
            "url": j.get("hostedUrl", ""),
            "source": "lever",
            "remote": remote,
            "employment_type": cats.get("commitment") or "",
            "description": description,
            "posted_at": _parse_epoch_ms(j.get("createdAt")),
        })
    return jobs
