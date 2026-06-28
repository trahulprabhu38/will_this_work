"""ATS adapters. Each module exposes fetch(company) -> list[normalized job dict].

Normalized job dict keys:
    external_id, company, title, location, url, source, remote,
    employment_type (optional; "" when the ATS omits it), description, posted_at
"""
USER_AGENT = "devops-jobs-radar/1.0 (+https://github.com/)"
TIMEOUT = 25
