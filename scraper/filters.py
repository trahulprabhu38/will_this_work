"""Role / experience / location filtering.

Goal: keep DevOps-family roles for junior candidates (up to 2 years of
experience), full-time only, located in India or remote. A non-senior posting
with no stated experience is kept (recall) — the seniority gate already removes
the obvious mid/senior roles, and any JD that explicitly asks for >2 years is
dropped.
"""
import html
import re

# --- DevOps role detection -------------------------------------------------
DEVOPS_KEYWORDS = [
    "devops", "dev ops", "sre", "site reliability", "reliability engineer",
    "platform engineer", "platform engineering", "infrastructure engineer",
    "infra engineer", "cloud engineer", "cloud infrastructure",
    "build and release", "build & release", "release engineer",
    "observability", "deployment engineer",
]

# title substring -> category label (first match wins, order matters)
CATEGORY_MAP = [
    (("site reliability", "sre", "reliability engineer"), "SRE"),
    (("platform",), "Platform"),
    (("infrastructure", "infra"), "Infrastructure"),
    (("cloud",), "Cloud"),
    (("build and release", "build & release", "release engineer"), "Release"),
    (("observability",), "Observability"),
    (("devops", "dev ops"), "DevOps"),
]

# --- Seniority detection (reject these) ------------------------------------
SENIORITY_EXCLUDE = [
    "senior", "staff", "principal", "lead ", " lead", "manager", "head of",
    "director", "architect", "vice president", " vp", "expert", "iv", "iii",
]
_SR_RE = re.compile(r"\b(sr|snr)\b", re.IGNORECASE)
# Level II and above (roman numerals as standalone words)
_LEVEL_RE = re.compile(r"\b(ii|iii|iv|v|vi)\b", re.IGNORECASE)
_NUM_LEVEL_RE = re.compile(r"\b(?:level|l)\s*[2-9]\b", re.IGNORECASE)

# --- Roles that share our keywords but are NOT DevOps engineering (reject) ---
# Two groups:
#  1. Go-to-market / non-engineering ("Developer Advocate - Observability",
#     "Customer Success Engineer / DevOps", "Solutions Architect").
#  2. Adjacent technical roles that hit keywords like "deployment engineer" or
#     "infrastructure" without being DevOps: AI deployment / forward-deployed /
#     solutions / ML-research / data roles (e.g. OpenAI "AI Deployment
#     Engineer", "Forward Deployed Engineer", "Research Engineer").
NON_DEVOPS = [
    # go-to-market / non-engineering
    "marketer", "marketing", "advocate", "evangelist", "developer relations",
    "sales", "account executive", "recruiter", "customer success",
    "solutions consultant", "pre-sales", "presales", "solutions engineer",
    "solutions architect", "support engineer", "technical account",
    "implementation", "onboarding",
    # adjacent technical roles that aren't DevOps
    "ai deployment", "forward deployed", "forward-deployed",
    "deployment strategist", "deployment specialist", "field engineer",
    "applied scientist", "research scientist", "research engineer",
    "data scientist", "data analyst", "scientist",
    "frontend", "front-end", "front end", "mobile engineer",
    "mobile developer", "ios engineer", "android engineer",
]

# --- Junior / entry detection (accept these) -------------------------------
JUNIOR_INCLUDE = [
    "intern", "internship", "graduate", "trainee", "junior", "jr.", "jr ",
    "associate", "fresher", "entry level", "entry-level", "early career",
    "early-career", "campus", "apprentice", "new grad", "university grad",
]

# --- Location ---------------------------------------------------------------
INDIA_TERMS = [
    "india", "bangalore", "bengaluru", "hyderabad", "pune", "mumbai", "delhi",
    "gurgaon", "gurugram", "noida", "chennai", "kolkata", "ahmedabad", "indore",
    "jaipur", "kochi", "cochin", "coimbatore", "trivandrum",
    "thiruvananthapuram", "mysore", "mysuru", "chandigarh", "nagpur",
]
REMOTE_TERMS = ["remote", "anywhere", "work from home", "wfh", "distributed"]

MAX_EXPERIENCE = 2  # years

# --- Full-time gate ---------------------------------------------------------
# Internships / co-ops are not full-time. Word boundaries so "internal" etc. are
# safe. employment_type (when the ATS provides it) catches part-time/contract.
_NON_FULLTIME_TITLE_RE = re.compile(
    r"\b(intern|interns|internship|co-?op|working student)\b", re.IGNORECASE
)
_NON_FULLTIME_TYPES = (
    "parttime", "part-time", "contract", "contractor", "temporary", "temp",
    "seasonal", "intern", "internship", "freelance", "apprentice",
)


def strip_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)


def parse_min_experience(text: str):
    """Return the minimum years of experience mentioned, or None if unknown."""
    if not text:
        return None
    t = text.lower()
    candidates = []
    # year/years/yr/yrs are all accepted (titles often abbreviate: "(4-8yrs)").
    yr = r"y(?:ea)?rs?\b"
    # ranges: "1-3 years", "2 to 4 yrs", "4-8yrs"
    for m in re.finditer(rf"(\d{{1,2}})\s*(?:-|to|–|—)\s*(\d{{1,2}})\s*\+?\s*{yr}", t):
        candidates.append(int(m.group(1)))
    # single: "3+ years", "minimum 2 years", "at least 2 yrs", "2 years"
    for m in re.finditer(rf"(\d{{1,2}})\s*\+?\s*{yr}", t):
        candidates.append(int(m.group(1)))
    if not candidates:
        return None
    return min(candidates)


def categorize(title: str):
    tl = title.lower()
    for keys, label in CATEGORY_MAP:
        if any(k in tl for k in keys):
            return label
    return None


def is_devops(title: str) -> bool:
    tl = title.lower()
    return any(k in tl for k in DEVOPS_KEYWORDS)


def is_non_devops(title: str) -> bool:
    tl = title.lower()
    return any(w in tl for w in NON_DEVOPS)


def has_seniority(title: str) -> bool:
    tl = title.lower()
    if any(w in tl for w in SENIORITY_EXCLUDE):
        return True
    if _SR_RE.search(title) or _LEVEL_RE.search(title) or _NUM_LEVEL_RE.search(title):
        return True
    return False


def is_junior_title(title: str) -> bool:
    tl = title.lower()
    return any(w in tl for w in JUNIOR_INCLUDE)


def is_full_time(job: dict) -> bool:
    """Reject internships/co-ops and anything an ATS flags as non-full-time.

    When the employment type is unknown (e.g. Greenhouse never exposes it) we
    keep the role — the vast majority of such listings are full-time.
    """
    if _NON_FULLTIME_TITLE_RE.search(job.get("title") or ""):
        return False
    et = (job.get("employment_type") or "").lower().replace(" ", "").replace("-", "")
    if et and any(x.replace("-", "") in et for x in _NON_FULLTIME_TYPES):
        return False
    return True


def evaluate_location(location: str, remote_flag: bool):
    loc = (location or "").lower()
    is_remote = bool(remote_flag) or any(r in loc for r in REMOTE_TERMS)
    in_india = any(term in loc for term in INDIA_TERMS)
    keep = in_india or is_remote
    return keep, is_remote, in_india


def evaluate(job: dict):
    """Return enrichment dict if the job matches, else None."""
    title = job.get("title") or ""

    if not is_devops(title):
        return None
    if is_non_devops(title):
        return None
    if has_seniority(title):
        return None
    if not is_full_time(job):
        return None

    # Experience can be stated in the title ("SRE - Azure (4-8yrs)") or the JD;
    # take the smallest year figure found in either.
    exps = [
        e for e in (
            parse_min_experience(title),
            parse_min_experience(strip_html(job.get("description", ""))),
        ) if e is not None
    ]
    min_exp = min(exps) if exps else None

    # Hard reject anything that explicitly wants more than 2 years. A posting
    # with no stated experience is kept: the seniority gate above already
    # removed the obvious mid/senior roles, so the remaining unknowns are
    # treated as junior-eligible (recall over precision).
    if min_exp is not None and min_exp > MAX_EXPERIENCE:
        return None

    keep_loc, is_remote, in_india = evaluate_location(
        job.get("location"), job.get("remote", False)
    )
    if not keep_loc:
        return None

    return {
        "category": categorize(title) or "DevOps",
        "min_experience": min_exp,
        "remote": is_remote,
        "in_india": in_india,
    }
