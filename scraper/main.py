import logging
import os
import time

import yaml

from ats import ashby, greenhouse, lever, smartrecruiters
from db import init_db, upsert_jobs
from filters import evaluate

log = logging.getLogger("scraper")

PROVIDERS = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
    "smartrecruiters": smartrecruiters.fetch,
}


def load_companies(path: str):
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    return data.get("companies", [])


def run_once(companies):
    stats = {"companies_ok": 0, "companies_err": 0, "fetched": 0, "matched": 0}
    matches = []

    for c in companies:
        provider = c.get("provider")
        name = c.get("name", c.get("token"))
        fetch = PROVIDERS.get(provider)
        if not fetch:
            log.warning("unknown provider %r for %s", provider, name)
            continue
        try:
            jobs = fetch(c)
        except Exception as e:  # noqa: BLE001 - never let one company break a run
            stats["companies_err"] += 1
            log.warning("fetch failed: %s (%s): %s", name, provider, e)
            continue

        stats["companies_ok"] += 1
        stats["fetched"] += len(jobs)
        kept = 0
        for j in jobs:
            enrichment = evaluate(j)
            if enrichment:
                j.update(enrichment)
                matches.append(j)
                kept += 1
        if kept:
            log.info("%s: %d/%d matched", name, kept, len(jobs))

    stats["matched"] = len(matches)
    upsert_jobs(matches)
    log.info("RUN COMPLETE %s", stats)
    return stats


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    init_db()
    companies = load_companies(os.getenv("COMPANIES_FILE", "companies.yaml"))
    log.info("loaded %d companies", len(companies))

    interval = int(os.getenv("SCRAPE_INTERVAL_SECONDS", "0"))
    while True:
        try:
            run_once(companies)
        except Exception:  # noqa: BLE001
            log.exception("run failed")
        if interval <= 0:
            break
        log.info("sleeping %ds until next run", interval)
        time.sleep(interval)


if __name__ == "__main__":
    main()
