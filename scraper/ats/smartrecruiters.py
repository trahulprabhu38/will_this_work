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
    base = f"https://api.smartrecruiters.com/v1/companies/{token}/postings"
    headers = {"User-Agent": USER_AGENT}

    jobs = []
    offset, limit = 0, 100
    while True:
        resp = requests.get(
            base, params={"limit": limit, "offset": offset},
            timeout=TIMEOUT, headers=headers,
        )
        resp.raise_for_status()
        data = resp.json()
        content = data.get("content", [])
        for j in content:
            loc = j.get("location", {}) or {}
            parts = [loc.get("city"), loc.get("region"), loc.get("country")]
            location = ", ".join(p for p in parts if p)
            remote = bool(loc.get("remote"))
            posting_id = j.get("id") or j.get("ref")
            emp = (j.get("typeOfEmployment") or {}).get("label", "") or ""
            jobs.append({
                "external_id": str(posting_id),
                "company": company["name"],
                "title": j.get("name", "") or "",
                "location": location,
                "url": f"https://jobs.smartrecruiters.com/{token}/{posting_id}",
                "source": "smartrecruiters",
                "remote": remote,
                "employment_type": emp,
                # The list endpoint omits the JD, so experience can only be
                # inferred from the title for this provider.
                "description": "",
                "posted_at": _parse_iso(j.get("releasedDate")),
            })
        total = data.get("totalFound", 0)
        offset += limit
        if offset >= total or not content:
            break
    return jobs
