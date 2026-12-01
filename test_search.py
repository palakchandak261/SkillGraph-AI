"""Test all career searches."""
import urllib.request, json

BASE = "http://localhost:8000/api/careers/search"
QUERIES = [
    "frontend", "frontend developer", "devops", "ml engineer",
    "react developer", "backend", "cloud architect", "ui ux",
    "ux designer", "data scientist", "cybersecurity", "android",
    "ios developer", "qa engineer", "product manager", "blockchain",
    "sap", "rpa", "embedded", "etl", "python developer",
    "data analyst", "data engineer", "site reliability",
    "solution architect", "technical lead", "scrum master",
    "salesforce", "automation", "network engineer",
]

ok = fail = 0
for q in QUERIES:
    try:
        url = f"{BASE}?q={q.replace(' ','+')}"
        with urllib.request.urlopen(url, timeout=8) as r:
            data = json.loads(r.read())
        if data:
            top = data[0]
            print(f"  OK  '{q}' → {top['title']} ({top['posting_count']} jobs)")
            ok += 1
        else:
            print(f"  EMPTY '{q}'")
            fail += 1
    except Exception as e:
        print(f"  ERR '{q}': {e}")
        fail += 1

print(f"\n{ok} OK, {fail} FAIL out of {len(QUERIES)}")
