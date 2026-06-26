package main

import (
	"database/sql"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	_ "github.com/lib/pq"
)

var (
	db                *sql.DB
	activeWindowDays  = 10
)

type Job struct {
	ID            string     `json:"id"`
	Company       string     `json:"company"`
	Title         string     `json:"title"`
	Location      string     `json:"location"`
	URL           string     `json:"url"`
	Source        string     `json:"source"`
	Category      string     `json:"category"`
	Remote        bool       `json:"remote"`
	MinExperience *int       `json:"min_experience"`
	PostedAt      *time.Time `json:"posted_at"`
	FirstSeen     time.Time  `json:"first_seen"`
	LastSeen      time.Time  `json:"last_seen"`
}

type NameCount struct {
	Name  string `json:"name"`
	Count int    `json:"count"`
}

func main() {
	dsn := os.Getenv("DATABASE_URL")
	if dsn == "" {
		log.Fatal("DATABASE_URL is required")
	}
	if v := os.Getenv("ACTIVE_WINDOW_DAYS"); v != "" {
		if n, err := strconv.Atoi(v); err == nil {
			activeWindowDays = n
		}
	}

	var err error
	db, err = sql.Open("postgres", dsn)
	if err != nil {
		log.Fatalf("open db: %v", err)
	}
	db.SetMaxOpenConns(10)

	// Wait for the database to be reachable.
	for i := 0; i < 30; i++ {
		if err = db.Ping(); err == nil {
			break
		}
		log.Printf("waiting for db... (%v)", err)
		time.Sleep(2 * time.Second)
	}
	if err != nil {
		log.Fatalf("db unreachable: %v", err)
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/api/health", handleHealth)
	mux.HandleFunc("/api/jobs", handleJobs)
	mux.HandleFunc("/api/stats", handleStats)
	mux.HandleFunc("/api/companies", handleCompanies)

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}
	log.Printf("backend listening on :%s (active window %dd)", port, activeWindowDays)
	log.Fatal(http.ListenAndServe(":"+port, withCORS(mux)))
}

func withCORS(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Access-Control-Allow-Methods", "GET, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Content-Type")
		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusNoContent)
			return
		}
		next.ServeHTTP(w, r)
	})
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func handleHealth(w http.ResponseWriter, r *http.Request) {
	if err := db.Ping(); err != nil {
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"status": "down"})
		return
	}
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

// activeClause returns a SQL predicate (using the given placeholder index) that
// keeps only jobs seen within the active window.
func activeClause(idx int) string {
	return fmt.Sprintf("last_seen > now() - ($%d || ' days')::interval", idx)
}

func handleJobs(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()

	where := []string{activeClause(1)}
	args := []any{strconv.Itoa(activeWindowDays)}
	add := func(clause string, val any) {
		args = append(args, val)
		where = append(where, fmt.Sprintf(clause, len(args)))
	}

	if v := q.Get("category"); v != "" {
		add("category = $%d", v)
	}
	if v := q.Get("source"); v != "" {
		add("source = $%d", v)
	}
	if v := q.Get("company"); v != "" {
		add("company = $%d", v)
	}
	if v := q.Get("remote"); v == "true" {
		where = append(where, "remote = TRUE")
	}
	if v := strings.TrimSpace(q.Get("q")); v != "" {
		args = append(args, v)
		i := len(args)
		where = append(where, fmt.Sprintf(
			"(title ILIKE '%%' || $%d || '%%' OR company ILIKE '%%' || $%d || '%%')", i, i,
		))
	}

	limit := clampInt(q.Get("limit"), 100, 1, 500)
	offset := clampInt(q.Get("offset"), 0, 0, 1_000_000)

	whereSQL := strings.Join(where, " AND ")

	// Total count.
	var total int
	countSQL := "SELECT count(*) FROM jobs WHERE " + whereSQL
	if err := db.QueryRow(countSQL, args...).Scan(&total); err != nil {
		log.Printf("count error: %v", err)
		writeJSON(w, http.StatusInternalServerError, map[string]string{"error": "query failed"})
		return
	}

	listSQL := "SELECT id, company, title, COALESCE(location,''), COALESCE(url,''), " +
		"source, COALESCE(category,''), remote, min_experience, posted_at, first_seen, last_seen " +
		"FROM jobs WHERE " + whereSQL +
		" ORDER BY COALESCE(posted_at, first_seen) DESC " +
		fmt.Sprintf("LIMIT %d OFFSET %d", limit, offset)

	rows, err := db.Query(listSQL, args...)
	if err != nil {
		log.Printf("list error: %v", err)
		writeJSON(w, http.StatusInternalServerError, map[string]string{"error": "query failed"})
		return
	}
	defer rows.Close()

	jobs := []Job{}
	for rows.Next() {
		var j Job
		if err := rows.Scan(&j.ID, &j.Company, &j.Title, &j.Location, &j.URL,
			&j.Source, &j.Category, &j.Remote, &j.MinExperience,
			&j.PostedAt, &j.FirstSeen, &j.LastSeen); err != nil {
			log.Printf("scan error: %v", err)
			continue
		}
		jobs = append(jobs, j)
	}

	writeJSON(w, http.StatusOK, map[string]any{
		"total":  total,
		"limit":  limit,
		"offset": offset,
		"jobs":   jobs,
	})
}

func handleStats(w http.ResponseWriter, r *http.Request) {
	active := activeClause(1)
	arg := strconv.Itoa(activeWindowDays)

	var total, remote, new24h int
	_ = db.QueryRow("SELECT count(*) FROM jobs WHERE "+active, arg).Scan(&total)
	_ = db.QueryRow("SELECT count(*) FROM jobs WHERE "+active+" AND remote = TRUE", arg).Scan(&remote)
	_ = db.QueryRow("SELECT count(*) FROM jobs WHERE "+active+" AND first_seen > now() - interval '24 hours'", arg).Scan(&new24h)

	byCategory := groupBy("category", active, arg)
	bySource := groupBy("source", active, arg)
	byCompany := groupByLimited("company", active, arg, 15)

	writeJSON(w, http.StatusOK, map[string]any{
		"total":       total,
		"remote":      remote,
		"new_24h":     new24h,
		"by_category": byCategory,
		"by_source":   bySource,
		"by_company":  byCompany,
		"updated_at":  time.Now().UTC(),
	})
}

func handleCompanies(w http.ResponseWriter, r *http.Request) {
	rows, err := db.Query(
		"SELECT DISTINCT company FROM jobs WHERE "+activeClause(1)+" ORDER BY company",
		strconv.Itoa(activeWindowDays),
	)
	if err != nil {
		writeJSON(w, http.StatusInternalServerError, map[string]string{"error": "query failed"})
		return
	}
	defer rows.Close()
	out := []string{}
	for rows.Next() {
		var c string
		if err := rows.Scan(&c); err == nil {
			out = append(out, c)
		}
	}
	writeJSON(w, http.StatusOK, out)
}

func groupBy(col, active, arg string) []NameCount {
	return runGroup(fmt.Sprintf(
		"SELECT COALESCE(%s,'Unknown') n, count(*) c FROM jobs WHERE %s GROUP BY 1 ORDER BY 2 DESC",
		col, active), arg)
}

func groupByLimited(col, active, arg string, limit int) []NameCount {
	return runGroup(fmt.Sprintf(
		"SELECT COALESCE(%s,'Unknown') n, count(*) c FROM jobs WHERE %s GROUP BY 1 ORDER BY 2 DESC LIMIT %d",
		col, active, limit), arg)
}

func runGroup(query, arg string) []NameCount {
	out := []NameCount{}
	rows, err := db.Query(query, arg)
	if err != nil {
		log.Printf("group error: %v", err)
		return out
	}
	defer rows.Close()
	for rows.Next() {
		var nc NameCount
		if err := rows.Scan(&nc.Name, &nc.Count); err == nil {
			out = append(out, nc)
		}
	}
	return out
}

func clampInt(s string, def, lo, hi int) int {
	if s == "" {
		return def
	}
	n, err := strconv.Atoi(s)
	if err != nil {
		return def
	}
	if n < lo {
		return lo
	}
	if n > hi {
		return hi
	}
	return n
}
