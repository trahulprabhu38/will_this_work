"""Verify candidate ATS tokens live and report job + DevOps-match counts.

Run:  .venv/bin/python verify_companies.py
Prints, for each candidate, whether the token is valid (HTTP 200 with jobs) and
how many of its postings pass the DevOps filter. Only valid ones should be added
to companies.yaml.
"""
import concurrent.futures as cf
import sys

from ats import ashby, greenhouse, lever, smartrecruiters
import filters as f
from filters import strip_html

PROV = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
    "smartrecruiters": smartrecruiters.fetch,
}

# (provider, token, name)
CANDIDATES = [
    # ---------------- Greenhouse ----------------
    ("greenhouse", "docker", "Docker"),
    ("greenhouse", "hashicorp", "HashiCorp"),
    ("greenhouse", "snyk", "Snyk"),
    ("greenhouse", "confluent", "Confluent"),
    ("greenhouse", "fivetran", "Fivetran"),
    ("greenhouse", "plaid", "Plaid"),
    ("greenhouse", "benchling", "Benchling"),
    ("greenhouse", "anduril", "Anduril"),
    ("greenhouse", "scaleai", "Scale AI"),
    ("greenhouse", "airtable", "Airtable"),
    ("greenhouse", "retool", "Retool"),
    ("greenhouse", "sentry", "Sentry"),
    ("greenhouse", "fastly", "Fastly"),
    ("greenhouse", "chronosphere", "Chronosphere"),
    ("greenhouse", "launchdarkly", "LaunchDarkly"),
    ("greenhouse", "pendo", "Pendo"),
    ("greenhouse", "amplitude", "Amplitude"),
    ("greenhouse", "mixpanel", "Mixpanel"),
    ("greenhouse", "gong", "Gong"),
    ("greenhouse", "lattice", "Lattice"),
    ("greenhouse", "rippling", "Rippling"),
    ("greenhouse", "checkr", "Checkr"),
    ("greenhouse", "flexport", "Flexport"),
    ("greenhouse", "getcruise", "Cruise"),
    ("greenhouse", "mapbox", "Mapbox"),
    ("greenhouse", "pinterest", "Pinterest"),
    ("greenhouse", "wealthfront", "Wealthfront"),
    ("greenhouse", "sofi", "SoFi"),
    ("greenhouse", "marqeta", "Marqeta"),
    ("greenhouse", "wayfair", "Wayfair"),
    ("greenhouse", "cockroachlabs", "CockroachDB"),
    ("greenhouse", "yugabyte", "YugabyteDB"),
    ("greenhouse", "timescale", "Timescale"),
    ("greenhouse", "doordashusa", "DoorDash"),
    ("greenhouse", "block", "Block"),
    ("greenhouse", "anthropic", "Anthropic"),
    ("greenhouse", "duolingo", "Duolingo"),
    ("greenhouse", "thumbtack", "Thumbtack"),
    ("greenhouse", "nextdoor", "Nextdoor"),
    ("greenhouse", "earnin", "EarnIn"),
    ("greenhouse", "betterup", "BetterUp"),
    ("greenhouse", "carta", "Carta"),
    ("greenhouse", "addepar", "Addepar"),
    ("greenhouse", "verkada", "Verkada"),
    ("greenhouse", "applieaiintuitive", "Intuitive"),
    ("greenhouse", "tanium", "Tanium"),
    ("greenhouse", "sigmacomputing", "Sigma Computing"),
    ("greenhouse", "dbtlabs", "dbt Labs"),
    ("greenhouse", "hightouch", "Hightouch"),
    ("greenhouse", "census", "Census"),
    ("greenhouse", "monto", "Monte Carlo"),
    ("greenhouse", "starburst", "Starburst"),
    ("greenhouse", "imply", "Imply"),
    ("greenhouse", "aiven", "Aiven"),
    ("greenhouse", "weaviate", "Weaviate"),
    ("greenhouse", "pinecone", "Pinecone"),
    ("greenhouse", "weightsandbiases", "Weights & Biases"),
    ("greenhouse", "huggingface", "Hugging Face"),
    ("greenhouse", "harness", "Harness"),
    ("greenhouse", "spotdraft", "SpotDraft"),
    ("greenhouse", "razorpaysoftwareprivatelimited", "Razorpay"),
    ("greenhouse", "browserstack", "BrowserStack"),
    ("greenhouse", "chargebee", "Chargebee"),
    ("greenhouse", "freshworks", "Freshworks"),
    ("greenhouse", "innovaccer", "Innovaccer"),
    ("greenhouse", "gupshup", "Gupshup"),
    ("greenhouse", "hasura", "Hasura"),
    ("greenhouse", "zomato", "Zomato"),
    ("greenhouse", "swiggy", "Swiggy"),
    ("greenhouse", "atlassian", "Atlassian"),
    ("greenhouse", "canva", "Canva"),
    ("greenhouse", "grammarly", "Grammarly"),
    ("greenhouse", "wise", "Wise"),
    ("greenhouse", "monzo", "Monzo"),
    ("greenhouse", "gocardless", "GoCardless"),
    ("greenhouse", "checkout", "Checkout.com"),
    ("greenhouse", "deliveroo", "Deliveroo"),
    ("greenhouse", "bolt", "Bolt"),
    ("greenhouse", "zalando", "Zalando"),
    ("greenhouse", "delivery-hero", "Delivery Hero"),
    ("greenhouse", "personio", "Personio")
,
    # ---------------- Lever ----------------
    ("lever", "spotify", "Spotify"),
    ("lever", "palantir", "Palantir"),
    ("lever", "netflix", "Netflix"),
    ("lever", "attentive", "Attentive"),
    ("lever", "groww", "Groww"),
    ("lever", "razorpay", "Razorpay"),
    ("lever", "sliceit", "Slice"),
    ("lever", "navi", "Navi"),
    ("lever", "khatabook", "Khatabook"),
    ("lever", "sharechat", "ShareChat"),
    ("lever", "mohalla", "ShareChat"),
    ("lever", "upgrad", "upGrad"),
    ("lever", "vedantu", "Vedantu"),
    ("lever", "lambdatest", "LambdaTest"),
    ("lever", "zeta", "Zeta"),
    ("lever", "uniphore", "Uniphore"),
    ("lever", "yellowai", "Yellow.ai"),
    ("lever", "darwinbox", "Darwinbox"),
    ("lever", "whatfix", "Whatfix"),
    ("lever", "leadsquared", "LeadSquared"),
    ("lever", "netskope", "Netskope"),
    ("lever", "voiceflow", "Voiceflow"),
    ("lever", "plaid", "Plaid"),
    ("lever", "ramp", "Ramp"),
    ("lever", "nubank", "Nubank"),
    ("lever", "gojek", "Gojek"),
    ("lever", "kraken", "Kraken"),
    ("lever", "blockchain", "Blockchain.com"),
    ("lever", "epicgames", "Epic Games"),
    ("lever", "wealthsimple", "Wealthsimple"),
    ("lever", "faro", "Faro"),
    ("lever", "boards", "Boards"),
    ("lever", "scribd", "Scribd"),
    ("lever", "brex", "Brex"),
    ("lever", "swiggy", "Swiggy"),
    ("lever", "meeshohq", "Meesho"),
    ("lever", "turing", "Turing"),
    ("lever", "postman", "Postman"),
    ("lever", "highlevel", "HighLevel")
,
    # ---------------- Ashby ----------------
    ("ashby", "replit", "Replit"),
    ("ashby", "runwayml", "Runway"),
    ("ashby", "perplexity", "Perplexity"),
    ("ashby", "mistral", "Mistral AI"),
    ("ashby", "hex", "Hex"),
    ("ashby", "modallabs", "Modal"),
    ("ashby", "baseten", "Baseten"),
    ("ashby", "together", "Together AI"),
    ("ashby", "togetherai", "Together AI"),
    ("ashby", "fal", "fal.ai"),
    ("ashby", "anysphere", "Cursor"),
    ("ashby", "supabase", "Supabase"),
    ("ashby", "neon", "Neon"),
    ("ashby", "neondatabase", "Neon"),
    ("ashby", "railway", "Railway"),
    ("ashby", "render", "Render"),
    ("ashby", "resend", "Resend"),
    ("ashby", "dub", "Dub"),
    ("ashby", "calcom", "Cal.com"),
    ("ashby", "browserbase", "Browserbase"),
    ("ashby", "mintlify", "Mintlify"),
    ("ashby", "elevenlabs", "ElevenLabs"),
    ("ashby", "harvey", "Harvey"),
    ("ashby", "sierra", "Sierra"),
    ("ashby", "decagon", "Decagon"),
    ("ashby", "glean", "Glean"),
    ("ashby", "writer", "Writer"),
    ("ashby", "abnormalsecurity", "Abnormal Security"),
    ("ashby", "wiz", "Wiz"),
    ("ashby", "openstore", "OpenStore"),
    ("ashby", "mercor", "Mercor"),
    ("ashby", "scale", "Scale AI"),
    ("ashby", "weaviate", "Weaviate"),
    ("ashby", "tldraw", "tldraw"),
    ("ashby", "zepto", "Zepto"),
    ("ashby", "zeptonow", "Zepto"),
    ("ashby", "warp", "Warp"),
    ("ashby", "loops", "Loops"),
    ("ashby", "knock", "Knock"),
    ("ashby", "vercel", "Vercel"),
    ("ashby", "gumroad", "Gumroad"),
    ("ashby", "huggingface", "Hugging Face"),
    ("ashby", "cresta", "Cresta"),
    ("ashby", "assemblyai", "AssemblyAI"),
    ("ashby", "lambdalabs", "Lambda"),
    ("ashby", "groq", "Groq"),
    ("ashby", "crusoe", "Crusoe"),
    ("ashby", "substack", "Substack")
,
    # ---------------- SmartRecruiters ----------------
    ("smartrecruiters", "Siemens", "Siemens"),
    ("smartrecruiters", "Allianz", "Allianz"),
    ("smartrecruiters", "Square", "Square"),
    ("smartrecruiters", "Deutsche", "Deutsche Telekom"),
    ("smartrecruiters", "BoschGroup", "Bosch"),
    ("smartrecruiters", "Publicis", "Publicis"),
    ("smartrecruiters", "Avalara", "Avalara"),
    ("smartrecruiters", "WesternDigital", "Western Digital"),
    ("smartrecruiters", "Wipro", "Wipro"),
    ("smartrecruiters", "BoschGroupIndia", "Bosch India"),
]


def check(item):
    provider, token, name = item
    try:
        jobs = PROV[provider]({"token": token, "name": name})
    except Exception as e:  # noqa: BLE001
        return (provider, token, name, "ERR", 0, 0, str(e)[:60])
    matched = 0
    for j in jobs:
        if f.evaluate(j):
            matched += 1
    status = "OK" if jobs else "EMPTY"
    return (provider, token, name, status, len(jobs), matched, "")


def main():
    results = []
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        for r in ex.map(check, CANDIDATES):
            results.append(r)

    valid = [r for r in results if r[3] == "OK"]
    valid.sort(key=lambda r: (-r[5], -r[4]))
    print("\n==== VALID TOKENS (HTTP 200 with jobs) ====")
    print(f"{'provider':16}{'token':28}{'jobs':>6}{'devops':>8}")
    for p, t, n, s, total, m, _ in valid:
        print(f"{p:16}{t:28}{total:>6}{m:>8}")

    bad = [r for r in results if r[3] != "OK"]
    print(f"\n==== INVALID / EMPTY ({len(bad)}) ====")
    for p, t, n, s, total, m, err in bad:
        print(f"{s:6}{p:16}{t:24}{err}")

    print(f"\n{len(valid)}/{len(results)} candidates valid.")


if __name__ == "__main__":
    sys.exit(main())
