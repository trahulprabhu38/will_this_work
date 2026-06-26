CREATE TABLE IF NOT EXISTS jobs (
    id             TEXT PRIMARY KEY,          -- source:company-slug:external_id
    company        TEXT NOT NULL,
    title          TEXT NOT NULL,
    location       TEXT,
    url            TEXT,
    source         TEXT NOT NULL,             -- greenhouse | lever | ashby | smartrecruiters
    category       TEXT,                      -- DevOps | SRE | Platform | Cloud | ...
    remote         BOOLEAN NOT NULL DEFAULT FALSE,
    min_experience INTEGER,                   -- parsed minimum years required (NULL = unknown)
    posted_at      TIMESTAMPTZ,
    first_seen     TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen      TIMESTAMPTZ NOT NULL DEFAULT now(),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_jobs_last_seen   ON jobs (last_seen);
CREATE INDEX IF NOT EXISTS idx_jobs_category    ON jobs (category);
CREATE INDEX IF NOT EXISTS idx_jobs_source      ON jobs (source);
CREATE INDEX IF NOT EXISTS idx_jobs_company     ON jobs (company);
CREATE INDEX IF NOT EXISTS idx_jobs_posted_at   ON jobs (posted_at);
