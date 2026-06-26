import logging
import os
import re

import psycopg2
import psycopg2.extras

log = logging.getLogger(__name__)

DDL = """
CREATE TABLE IF NOT EXISTS jobs (
    id             TEXT PRIMARY KEY,
    company        TEXT NOT NULL,
    title          TEXT NOT NULL,
    location       TEXT,
    url            TEXT,
    source         TEXT NOT NULL,
    category       TEXT,
    remote         BOOLEAN NOT NULL DEFAULT FALSE,
    min_experience INTEGER,
    posted_at      TIMESTAMPTZ,
    first_seen     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen      TIMESTAMPTZ NOT NULL DEFAULT now(),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS idx_jobs_last_seen ON jobs (last_seen);
CREATE INDEX IF NOT EXISTS idx_jobs_category  ON jobs (category);
CREATE INDEX IF NOT EXISTS idx_jobs_source    ON jobs (source);
CREATE INDEX IF NOT EXISTS idx_jobs_company   ON jobs (company);
"""

UPSERT = """
INSERT INTO jobs
    (id, company, title, location, url, source, category, remote,
     min_experience, posted_at, first_seen, last_seen, is_active)
VALUES %s
ON CONFLICT (id) DO UPDATE SET
    company        = EXCLUDED.company,
    title          = EXCLUDED.title,
    location       = EXCLUDED.location,
    url            = EXCLUDED.url,
    category       = EXCLUDED.category,
    remote         = EXCLUDED.remote,
    min_experience = EXCLUDED.min_experience,
    posted_at      = EXCLUDED.posted_at,
    last_seen      = now(),
    is_active      = TRUE;
"""

_ROW_TMPL = "(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now(),now(),TRUE)"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")


def get_conn():
    dsn = os.environ["DATABASE_URL"]
    return psycopg2.connect(dsn)


def init_db():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(DDL)
        conn.commit()
    log.info("database schema ready")


def upsert_jobs(jobs):
    if not jobs:
        return
    rows = []
    for j in jobs:
        jid = f"{j['source']}:{slugify(j['company'])}:{j['external_id']}"
        rows.append((
            jid,
            j["company"],
            j["title"],
            j.get("location"),
            j.get("url"),
            j["source"],
            j.get("category"),
            bool(j.get("remote", False)),
            j.get("min_experience"),
            j.get("posted_at"),
        ))
    with get_conn() as conn, conn.cursor() as cur:
        psycopg2.extras.execute_values(
            cur, UPSERT, rows, template=_ROW_TMPL, page_size=200
        )
        conn.commit()
    log.info("upserted %d matching jobs", len(rows))
