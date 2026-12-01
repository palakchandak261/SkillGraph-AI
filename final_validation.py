"""Complete final validation of all endpoints including the 3 new features."""
import urllib.request, json, sys

BASE = "http://localhost:8000/api"
PASS = FAIL = 0

def get(path, label, check_fn=None):
    global PASS, FAIL
    try:
        with urllib.request.urlopen(f"{BASE}{path}", timeout=20) as r:
            d = json.loads(r.read())
        if check_fn:
            msg = check_fn(d)
            if msg:
                print(f"  FAIL {label}: {msg}")
                FAIL += 1
                return d
        print(f"  PASS {label}")
        PASS += 1
        return d
    except Exception as e:
        print(f"  FAIL {label}: {e}")
        FAIL += 1
        return {}

def post(path, payload, label, check_fn=None):
    global PASS, FAIL
    try:
        body = json.dumps(payload).encode()
        req = urllib.request.Request(f"{BASE}{path}", data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read())
        if check_fn:
            msg = check_fn(d)
            if msg:
                print(f"  FAIL {label}: {msg}")
                FAIL += 1
                return d
        print(f"  PASS {label}")
        PASS += 1
        return d
    except Exception as e:
        print(f"  FAIL {label}: {e}")
        FAIL += 1
        return {}

print("=" * 60)
print("  FINAL PROJECT VALIDATION")
print("=" * 60)

# Core
get("/health", "Health", lambda d: None if d.get("database_connected") else "DB not connected")
get("/analytics/overview", "Analytics overview", lambda d: None if d.get("total_jobs", 0) > 0 else "No jobs")
get("/careers/search?q=data+scientist", "Career search - data scientist")
get("/careers/search?q=frontend", "Career search - frontend", lambda d: None if isinstance(d, list) and len(d) > 0 else "Empty result")
get("/careers/search?q=devops", "Career search - devops", lambda d: None if isinstance(d, list) and len(d) > 0 else "Empty result")
get("/careers/search?q=ml+engineer", "Career search - ml engineer", lambda d: None if isinstance(d, list) and len(d) > 0 else "Empty result")
get("/careers/search?q=backend+developer", "Career search - backend", lambda d: None if isinstance(d, list) and len(d) > 0 else "Empty result")
get("/careers/search?q=ui+ux", "Career search - ui ux", lambda d: None if isinstance(d, list) and len(d) > 0 else "Empty result")

# Career details
d = get("/careers/search?q=data+scientist", "")
if d and isinstance(d, list) and d:
    cid = d[0]["career_id"]
    get(f"/careers/{cid}/overview", "Career overview")
    get(f"/careers/{cid}/skills", "Career skills")
    get(f"/careers/{cid}/trends", "Career trends")
    get(f"/careers/{cid}/forecast", "Career forecast")

# Skills
get("/skills/search?q=python", "Skill search")
get("/analytics/skills?page=1&page_size=10", "Analytics skills")
get("/analytics/trends?skill_id=1", "Analytics trends")
get("/graph?limit=50", "Skill graph")
get("/datasets/status", "Dataset status")
get("/models/evaluation", "Model evaluations")
get("/market/dashboard", "Market dashboard")

# Student endpoints
post("/student/skill-gap", {"candidate_skills": ["python","sql"], "career_id": 1024}, "Skill gap analysis")
post("/student/roadmap", {"candidate_skills": ["python"], "career_id": 1024}, "Learning roadmap")

print("\n--- FEATURE 1: EMERGING SKILL RADAR ---")
d = get("/analytics/emerging?limit=15", "Emerging skills (15)", lambda d: None if isinstance(d, list) and len(d) > 0 else "Empty")
if d and isinstance(d, list):
    rising = [s for s in d if s.get("trend_direction") == "rising"]
    stable = [s for s in d if s.get("trend_direction") == "stable"]
    declining = [s for s in d if s.get("trend_direction") == "declining"]
    print(f"       Rising={len(rising)} Stable={len(stable)} Declining={len(declining)}")
    if rising:
        s = rising[0]
        print(f"       Top rising: {s['skill_name']} growth={s['annualised_growth_pct']:+.1f}%/yr conf={s['confidence']}")
    # Check real data fields
    if d[0].get("historical_series"):
        print(f"       Historical series: {len(d[0]['historical_series'])} months")
    if d[0].get("forecast_next_3m"):
        print(f"       Forecast M+1/2/3: {[round(x*100,2) for x in d[0]['forecast_next_3m']]}")

print("\n--- FEATURE 2: CAREER TRANSITION GRAPH ---")
d = get("/features/career-transition-path/1032?min_overlap=0.2&max_hops=2", "Transition paths from Data Analyst",
    lambda d: None if d.get("paths") is not None else "No paths key")
if d.get("paths"):
    paths = d["paths"]
    print(f"       Source: {d.get('source_title')}, Paths: {len(paths)}")
    for p in paths[:3]:
        chain = " -> ".join(n["title"] for n in p["nodes"])
        print(f"       [{p['hops']} hop, {p['total_transfer_pct']:.1f}%] {chain}")
    if paths and paths[0].get("edges"):
        edge = paths[0]["edges"][0]
        print(f"       Edge detail: shared={len(edge['shared_skills'])} skills, acquire={len(edge['skills_to_acquire'])}, effort={edge['estimated_effort']}")

print("\n--- FEATURE 3: SKILL GAP PRIORITY SCORE ---")
d = post("/features/skill-gap-priority",
    {"career_id": 1024, "candidate_skills": ["python", "sql", "git"]},
    "Skill gap priority score",
    lambda d: None if d.get("ranked_skills") else "No ranked_skills")
if d.get("ranked_skills"):
    sk = d["ranked_skills"][0]
    fb = sk["factor_breakdown"]
    print(f"       Career: {d['career_title']}, Missing: {d['total_missing']}")
    print(f"       #1: {sk['skill_name']} score={sk['composite_score']:.1f}/100")
    print(f"       Factors: D={fb['demand_frequency']['contribution_pts']:.1f} I={fb['onet_importance']['contribution_pts']:.1f} F={fb['forecast_momentum']['contribution_pts']:.1f} G={fb['graph_connectivity']['contribution_pts']:.1f}")
    print(f"       Formula: {sk['formula'][:60]}...")
    print(f"       Trend: {sk['forecast_trend']}")

print("\n--- SALARY CALIBRATION CHECK ---")
d = get("/market/dashboard", "")
if d.get("location_distribution"):
    print(f"       Top location: {d['location_distribution'][0]['location']} ({d['location_distribution'][0]['count']} jobs)")
print("  Checking Bengaluru FullStack salary floor...")
import sqlite3
conn = sqlite3.connect("data/skillgraph.db")
row = conn.execute("SELECT MIN(salary_min)/100000.0, AVG(salary_max)/100000.0 FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'").fetchone()
if row[0] and row[0] >= 7.0:
    print(f"  PASS Bengaluru FullStack min={row[0]:.1f} LPA (AmbitionBox floor: 7.0)")
    PASS += 1
else:
    print(f"  FAIL Bengaluru FullStack min={row[0]} LPA (should be >= 7.0)")
    FAIL += 1
conn.close()

print("\n--- FRONTEND BUILD ---")
import os
dist = os.path.join("frontend", "dist", "index.html")
if os.path.exists(dist):
    print(f"  PASS Frontend dist exists ({os.path.getsize(dist)} bytes)")
    PASS += 1
else:
    print("  FAIL Frontend dist missing — run npm run build")
    FAIL += 1

print("\n" + "=" * 60)
print(f"  TOTAL: {PASS+FAIL}  PASS: {PASS}  FAIL: {FAIL}")
print("=" * 60)
sys.exit(0 if FAIL == 0 else 1)
