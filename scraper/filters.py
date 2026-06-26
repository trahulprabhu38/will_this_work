"""Role / experience / location filtering.

Goal: keep ONLY DevOps-family roles for freshers and up-to-1-year experience,
located in India or remote. Precision is favoured over recall — we would rather
miss an ambiguous posting than show a senior role.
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

MAX_EXPERIENCE = 1  # years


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
    # ranges: "1-3 years", "2 to 4 years"
    for m in re.finditer(r"(\d{1,2})\s*(?:-|to|–|—)\s*(\d{1,2})\s*\+?\s*year", t):
        candidates.append(int(m.group(1)))
    # single: "3+ years", "minimum 2 years", "at least 2 years", "2 years"
    for m in re.finditer(r"(\d{1,2})\s*\+?\s*year", t):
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
    if has_seniority(title):
        return None

    junior = is_junior_title(title)
    min_exp = parse_min_experience(strip_html(job.get("description", "")))

    # Hard reject anything that explicitly wants more than 1 year.
    if min_exp is not None and min_exp > MAX_EXPERIENCE:
        return None

    # Entry-level gate: need a junior signal in the title OR an explicit <=1yr
    # requirement. Plain "DevOps Engineer" with no experience hint is dropped
    # to avoid pulling in mid/senior roles (precision over recall).
    entry = junior or (min_exp is not None and min_exp <= MAX_EXPERIENCE)
    if not entry:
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
