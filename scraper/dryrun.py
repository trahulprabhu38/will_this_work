"""Standalone smoke test: fetch + filter against live ATS APIs, no database.

Usage: python dryrun.py
Prints every job that passes the India/Remote + 0-1yr + DevOps filter.
"""
import sys

import yaml

from ats import ashby, greenhouse, lever, smartrecruiters
from filters import evaluate

PROVIDERS = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
    "smartrecruiters": smartrecruiters.fetch,
}


def main():
    companies = yaml.safe_load(open("companies.yaml"))["companies"]
    total_fetched = total_matched = 0
    for c in companies:
        fetch = PROVIDERS[c["provider"]]
        try:
            jobs = fetch(c)
        except Exception as e:  # noqa: BLE001
            print(f"  [skip] {c['name']}: {e}")
            continue
        total_fetched += len(jobs)
        for j in jobs:
            res = evaluate(j)
            if res:
                total_matched += 1
                exp = res["min_experience"]
                exp_s = f"{exp}yr" if exp is not None else "n/a"
                tags = res["category"] + ("/remote" if res["remote"] else "")
                print(f"  ✓ [{tags:20}] {j['company']:14} | {j['title'][:48]:48} | {j['location'][:24]:24} | exp={exp_s}")
    print(f"\nFetched {total_fetched} jobs, {total_matched} matched the filter.")


if __name__ == "__main__":
    sys.exit(main())
