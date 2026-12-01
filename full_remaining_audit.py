"""Full audit of all remaining issues."""
import urllib.request, json, sqlite3, subprocess, os
from pathlib import Path

BASE = "http://localhost:8000/api"
issues = []

def get(path, timeout=15):
    with urllib.request.urlopen(f"{BASE}{path}", timeout=timeout) as r:
        return json.loads(r.read())

def post(path, body, timeout=15):
    req = urllib.request.Request(f"{BASE}{path}", data=json.dumps(body).encode(), headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())

print("=" * 60)
print("  REMAINING ISSUES AUDIT")
print("=" * 60)

# 1. Skill names lowercase in DB (cosmetic but affects all UI)
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
lowercase_count = cur.execute("SELECT COUNT(*) FROM skills WHERE canonical_name != lower(canonical_name)").fetchone()[0]
all_skills = cur.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
print(f"\n[1] Skill name casing: {lowercase_count}/{all_skills} already uppercase ({all_skills - lowercase_count} still lowercase)")
if all_skills - lowercase_count > 100:
    issues.append("SKILL_CASING: Most skill names are still lowercase (bad UX in frontend cards)")

# 2. Emerging skill radar - all rising?
d = get("/analytics/emerging?limit=30")
rising   = sum(1 for s in d if s.get("trend_direction") == "rising")
stable   = sum(1 for s in d if s.get("trend_direction") == "stable")
declining = sum(1 for s in d if s.get("trend_direction") == "declining")
print(f"\n[2] Emerging skill trends: rising={rising} stable={stable} declining={declining}")
if declining == 0:
    issues.append("TRENDS: No declining skills shown - threshold needs tuning")

# 3. Career transition paths - is Data Analyst -> Data Scientist possible?
d = get("/features/career-transition-path/1032?min_overlap=0.15&max_hops=3")
path_titles = [[n["title"] for n in p["nodes"]] for p in d.get("paths",[])]
has_ds_path = any("Data Scientist" in titles for titles in path_titles)
print(f"\n[3] Career transitions from Data Analyst: {len(d.get('paths',[]))} paths")
print(f"    Has Data Scientist path: {has_ds_path}")
for p in path_titles[:3]:
    print(f"    {' -> '.join(p)}")
if not has_ds_path:
    issues.append("TRANSITION: Data Analyst -> Data Scientist path missing (classic example)")

# 4. Skill gap priority - are results meaningful?
d = post("/features/skill-gap-priority", {"career_id": 1024, "candidate_skills": ["python","sql","git"]})
if d.get("ranked_skills"):
    sk = d["ranked_skills"][0]
    fb = sk["factor_breakdown"]
    print(f"\n[4] Skill gap priority for Data Scientist:")
    print(f"    #1: {sk['skill_name']} score={sk['composite_score']:.1f}")
    print(f"    Factors: D={fb['demand_frequency']['contribution_pts']:.1f} I={fb['onet_importance']['contribution_pts']:.1f} F={fb['forecast_momentum']['contribution_pts']:.1f} G={fb['graph_connectivity']['contribution_pts']:.1f}")
    if sk["skill_name"] in ["python", "sql", "git"]:
        issues.append("PRIORITY: Priority score returning candidate-held skills as missing")
else:
    issues.append("PRIORITY: No ranked skills returned")

# 5. India market data quality report
d = get("/data-quality/report")
print(f"\n[5] Data quality report: confidence={d.get('market_confidence_index')} tier={d.get('confidence_tier')}")
print(f"    Skill extraction coverage: {d.get('records_audit',{}).get('skill_extraction_coverage_pct')}%")

# 6. Dataset sources
d = get("/datasets/status")
print(f"\n[6] Dataset sources: {len(d)} registered")
for ds in d:
    print(f"    {ds['name'][:50]} status={ds['processing_status']}")

# 7. Model evaluations in DB
d = get("/models/evaluation")
print(f"\n[7] Model evaluation records: {len(d)}")
for m in d:
    print(f"    [{m['model_type']}] {m['model_name'][:45]}")

# 8. Career search speed test
import time
t0 = time.time()
get("/careers/search?q=frontend+developer")
elapsed = round(time.time() - t0, 2)
print(f"\n[8] Career search latency: {elapsed}s")
if elapsed > 5:
    issues.append(f"PERF: Career search too slow ({elapsed}s) — scanning 1049 occupations")

# 9. Market dashboard growing skills
d = get("/market/dashboard")
growing = d.get("fast_growing_skills", [])
print(f"\n[9] Growing skills: {[s['skill_name'] for s in growing[:3]]}")
print(f"    Declining skills: {[s['skill_name'] for s in d.get('declining_demand_skills',[])[:3]]}")

# 10. Frontend build
fe_built = Path("frontend/dist/index.html").exists()
fe_size = Path("frontend/dist/assets").glob("*.js")
fe_js = list(Path("frontend/dist/assets").glob("*.js"))
print(f"\n[10] Frontend: built={fe_built}, JS bundles={len(fe_js)}")
if not fe_built:
    issues.append("FRONTEND: Not built")

# 11. All pages accessible via frontend proxy
fe_pages = ["/", "/future-radar", "/career-transitions", "/skill-priority", "/gap-analysis", "/roadmap"]
print(f"\n[11] Frontend pages (via proxy):")
for page in fe_pages:
    try:
        with urllib.request.urlopen(f"http://localhost:5173{page}", timeout=5) as r:
            print(f"    OK  {page}")
    except Exception as e:
        print(f"    FAIL {page}: {e}")

# 12. Run tests
print(f"\n[12] Running test suite...")
result = subprocess.run(["python","-m","pytest","backend/tests/","-q","--tb=no","--no-header"], capture_output=True, text=True, cwd=".", timeout=90)
last = result.stdout.strip().split('\n')[-1] if result.stdout.strip() else "no output"
print(f"    Result: {last}")
if "failed" in last:
    issues.append(f"TESTS: {last}")

conn.close()

print(f"\n{'='*60}")
if issues:
    print(f"REMAINING ISSUES ({len(issues)}):")
    for i, issue in enumerate(issues, 1):
        print(f"  {i}. {issue}")
else:
    print("  ALL CLEAR - no remaining issues")
print("="*60)
