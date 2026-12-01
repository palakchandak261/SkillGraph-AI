"""End-to-end API validation — checks every critical endpoint."""
import urllib.request, json, sys

BASE = "http://localhost:8000/api"
PASS, FAIL = 0, 0

def get(path, label, checks=None):
    global PASS, FAIL
    url = f"{BASE}{path}"
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = json.loads(r.read())
        if checks:
            for key, expected in checks.items():
                # Support nested key paths like "data_quality.completeness"
                val = data
                for k in key.split("."):
                    if isinstance(val, list): val = val[0] if val else {}
                    val = val.get(k, None) if isinstance(val, dict) else None
                ok = (val is not None) if expected == "exists" else (val == expected)
                if ok:
                    print(f"  PASS  {label} [{key}={val}]")
                    PASS += 1
                else:
                    print(f"  FAIL  {label} [{key}] expected={expected} got={val}")
                    FAIL += 1
        else:
            print(f"  PASS  {label}")
            PASS += 1
        return data
    except Exception as e:
        print(f"  FAIL  {label}: {e}")
        FAIL += 1
        return {}

def post(path, payload, label, checks=None):
    global PASS, FAIL
    url = f"{BASE}{path}"
    try:
        body = json.dumps(payload).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
        if checks:
            for key, expected in checks.items():
                val = data
                for k in key.split("."):
                    if isinstance(val, list): val = val[0] if val else {}
                    val = val.get(k, None) if isinstance(val, dict) else None
                ok = (val is not None) if expected == "exists" else (val == expected)
                if ok:
                    print(f"  PASS  {label} [{key}={val}]")
                    PASS += 1
                else:
                    print(f"  FAIL  {label} [{key}] expected={expected} got={val}")
                    FAIL += 1
        else:
            print(f"  PASS  {label}")
            PASS += 1
        return data
    except Exception as e:
        print(f"  FAIL  {label}: {e}")
        FAIL += 1
        return {}

print("=" * 60)
print("  API VALIDATION")
print("=" * 60)

# Health
get("/health", "Health check", {"database_connected": True})

# Analytics
d = get("/analytics/overview", "Analytics overview",
        {"total_jobs": "exists", "total_skills": "exists"})
jobs = d.get("total_jobs", 0)
skills = d.get("total_skills", 0)
print(f"       jobs={jobs}, skills={skills}")

get("/analytics/skills?page=1&page_size=10", "Analytics skills",
    {"items": "exists", "total": "exists"})

get("/analytics/trends?skill_id=1", "Analytics trends (demand obs)",
    {"trends": "exists"})

# Skills
get("/skills/search?q=python", "Skill search")
get("/skills/1", "Skill detail")
get("/skills/1/related", "Related skills")

# Graph
d = get("/graph?limit=50", "Skill graph")
n = len(d.get("nodes", []))
e = len(d.get("edges", []))
print(f"       nodes={n} edges={e}")

# Forecast
d = get("/forecast/1", "Forecast skill 1")
print(f"       model={d.get('model_name')}")

# Models
d = get("/models/evaluation", "Model evaluations")
print(f"       {len(d)} evaluation records")

# Careers
d = get("/careers/search?q=data+scientist", "Career search")
print(f"       {len(d)} results")
if d:
    cid = d[0]["career_id"]
    get(f"/careers/{cid}/overview", f"Career {cid} overview",
        {"posting_count": "exists"})
    get(f"/careers/{cid}/skills", f"Career {cid} skills")
    t = get(f"/careers/{cid}/trends", f"Career {cid} trends")
    print(f"       trends={len(t.get('trends', []))} points, source={t.get('data_source','?')}")
    fc = get(f"/careers/{cid}/forecast", f"Career {cid} forecast")
    if fc:
        print(f"       eligible={fc.get('is_eligible')}, model={fc.get('model_name')}, mae={fc.get('evaluation',{}).get('mae') if fc.get('evaluation') else 'N/A'}")

# Student endpoints
d = post("/student/skill-gap",
         {"candidate_skills": ["python","sql","docker"], "career_id": 1},
         "Skill gap analysis", {"skill_coverage": "exists"})
print(f"       coverage={d.get('skill_coverage')}%")

d = post("/student/roadmap",
         {"candidate_skills": ["python","sql"], "career_id": 1},
         "Learning roadmap", {"phases": "exists"})
print(f"       phases={len(d.get('phases', []))}")

d = post("/student/career-matches",
         {"skills": ["python","sql","machine learning"]},
         "Career matches")
print(f"       {len(d)} matches" if isinstance(d, list) else f"       {d}")

# Market dashboard
d = get("/market/dashboard", "Market dashboard",
        {"total_job_postings": "exists", "fast_growing_skills": "exists"})
print(f"       jobs={d.get('total_job_postings')}, growing={d.get('fast_growing_skills',[])[0].get('skill_name') if d.get('fast_growing_skills') else 'none'}")
print(f"       loc[0]={d.get('location_distribution',[])[0].get('location') if d.get('location_distribution') else 'none'}")

# Datasets
d = get("/datasets/status", "Dataset status")
print(f"       {len(d)} dataset sources")

# Data quality
get("/data-quality/report", "Data quality report")

# India market
get("/india/market-overview", "India market overview")
get("/india/data-coverage", "India data coverage")

print("\n" + "=" * 60)
print(f"  TOTAL: {PASS+FAIL}  PASS: {PASS}  FAIL: {FAIL}")
print("=" * 60)
sys.exit(0 if FAIL == 0 else 1)
