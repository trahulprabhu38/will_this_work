import { useEffect, useMemo, useState } from "react";

const API = import.meta.env.VITE_API_URL || "";

function useDebounced(value, ms) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

function timeAgo(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  const s = Math.floor((Date.now() - d.getTime()) / 1000);
  if (s < 3600) return `${Math.max(1, Math.floor(s / 60))}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

const CATEGORY_COLORS = {
  DevOps: "#3b82f6",
  SRE: "#a855f7",
  Platform: "#10b981",
  Cloud: "#06b6d4",
  Infrastructure: "#f59e0b",
  Release: "#ef4444",
  Observability: "#ec4899",
};

export default function App() {
  const [stats, setStats] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [category, setCategory] = useState("");
  const [source, setSource] = useState("");
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebounced(search, 350);

  const query = useMemo(() => {
    const p = new URLSearchParams();
    if (category) p.set("category", category);
    if (source) p.set("source", source);
    if (remoteOnly) p.set("remote", "true");
    if (debouncedSearch) p.set("q", debouncedSearch);
    p.set("limit", "300");
    return p.toString();
  }, [category, source, remoteOnly, debouncedSearch]);

  useEffect(() => {
    fetch(`${API}/api/stats`)
      .then((r) => r.json())
      .then(setStats)
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    fetch(`${API}/api/jobs?${query}`)
      .then((r) => {
        if (!r.ok) throw new Error(`API ${r.status}`);
        return r.json();
      })
      .then((d) => {
        setJobs(d.jobs || []);
        setTotal(d.total || 0);
        setError(null);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [query]);

  const categories = stats?.by_category || [];
  const sources = stats?.by_source || [];

  return (
    <div className="app">
      <header className="hero">
        <div>
          <h1>DevOps Jobs Radar</h1>
          <p className="subtitle">
            Junior DevOps · SRE · Cloud &amp; platform roles · up to 2 years
            experience · full-time · India &amp; Remote — pulled directly from
            company career systems every 6 hours
          </p>
        </div>
        {stats?.updated_at && (
          <span className="updated">Updated {timeAgo(stats.updated_at)}</span>
        )}
      </header>

      <section className="stat-row">
        <StatCard label="Open roles" value={stats?.total ?? "—"} accent="#3b82f6" />
        <StatCard label="New (24h)" value={stats?.new_24h ?? "—"} accent="#10b981" />
        <StatCard label="Remote" value={stats?.remote ?? "—"} accent="#06b6d4" />
        <StatCard label="Companies" value={stats?.by_company?.length ?? "—"} accent="#a855f7" />
      </section>

      <section className="controls">
        <input
          className="search"
          placeholder="Search role or company…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="chips">
          <Chip active={!category} onClick={() => setCategory("")}>
            All roles
          </Chip>
          {categories.map((c) => (
            <Chip
              key={c.name}
              active={category === c.name}
              color={CATEGORY_COLORS[c.name]}
              onClick={() => setCategory(category === c.name ? "" : c.name)}
            >
              {c.name} <span className="count">{c.count}</span>
            </Chip>
          ))}
        </div>
        <div className="chips">
          <select value={source} onChange={(e) => setSource(e.target.value)}>
            <option value="">All sources</option>
            {sources.map((s) => (
              <option key={s.name} value={s.name}>
                {s.name} ({s.count})
              </option>
            ))}
          </select>
          <label className="toggle">
            <input
              type="checkbox"
              checked={remoteOnly}
              onChange={(e) => setRemoteOnly(e.target.checked)}
            />
            Remote only
          </label>
        </div>
      </section>

      <div className="meta-line">
        {loading ? "Loading…" : `${jobs.length} of ${total} shown`}
        {error && <span className="err"> · {error}</span>}
      </div>

      <section className="jobs">
        {!loading && jobs.length === 0 && !error && (
          <div className="empty">
            No matching roles yet. The scraper runs every 6 hours — check back
            soon, or add more companies to <code>scraper/companies.yaml</code>.
          </div>
        )}
        {jobs.map((j) => (
          <a key={j.id} className="job" href={j.url} target="_blank" rel="noreferrer" title={`Open ${j.company} job posting`}>
            <div className="job-top">
              <span
                className="tag"
                style={{ background: (CATEGORY_COLORS[j.category] || "#64748b") + "22", color: CATEGORY_COLORS[j.category] || "#94a3b8" }}
              >
                {j.category}
              </span>
              {j.remote && <span className="tag remote">Remote</span>}
              <span className="tag exp">
                {j.min_experience != null ? `≤ ${j.min_experience} yr` : "Junior"}
              </span>
              <span className="ago">{timeAgo(j.posted_at || j.first_seen)}</span>
            </div>
            <h3>{j.title}</h3>
            <div className="job-bottom">
              <span className="company">{j.company}</span>
              <span className="loc">{j.location || "—"}</span>
            </div>
            <div className="job-cta">
              <span className="src">{j.source}</span>
              <span className="view">View role ↗</span>
            </div>
          </a>
        ))}
      </section>

      <footer>
        DevOps Jobs Radar · data scraped from public ATS APIs · for personal job
        search use
      </footer>
    </div>
  );
}

function StatCard({ label, value, accent }) {
  return (
    <div className="stat-card" style={{ borderTopColor: accent }}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function Chip({ active, color, onClick, children }) {
  return (
    <button
      className={`chip${active ? " active" : ""}`}
      onClick={onClick}
      style={active && color ? { background: color, borderColor: color } : undefined}
    >
      {children}
    </button>
  );
}
