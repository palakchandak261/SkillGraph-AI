"""Check exactly what's remaining to fix."""
import urllib.request, json, subprocess, os
from pathlib import Path

BASE = "http://localhost:8000/api"
issues = []

def check(label, url, method="GET", body=None):
    try:
        if method == "POST":
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type":"application/json"}, method="POST")
        else:
            req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=12) as r:
            d = json.loads(r.read())
        return d, None
    except Exception as e:
        return None, str(e)

# 1. Servers
d, e = check("health", f"{BASE}/health")
print(f"Backend: {'OK' if d else 'FAIL: '+str(e)}")
try:
    with urllib.request.urlopen("http://localhost:5173", timeout=5) as r:
        print(f"Frontend: OK (HTTP {r.status})")
except Exception as e:
    print(f"Frontend: FAIL {e}")

# 2. Emerging skill radar trend distribution
d, e = check("emerging", f"{BASE}/analytics/emerging?limit=30")
if d:
    rising = sum(1 for s in d if s.get("trend_direction")=="rising")
    stable = sum(1 for s in d if s.get("trend_direction")=="stable")
    declining = sum(1 for s in d if s.get("trend_direction")=="declining")
    print(f"\nEmerging skill radar: total={len(d)} rising={rising} stable={stable} declining={declining}")
    if stable == 0 and declining == 0:
        issues.append("FIX: Trend thresholds too tight — all skills showing as 'rising'")
        print("  ISSUE: Need to fix trend classification thresholds")
    else:
        print("  OK: Trend distribution looks correct")

# 3. Career search
searches = ["frontend","backend","devops","ml engineer","data scientist","android","ios developer","qa engineer","ui ux"]
print("\nCareer search results:")
for q in searches:
    d, e = check("search", f"{BASE}/careers/search?q={q.replace(' ','+')}")
    if d and isinstance(d, list) and len(d) > 0:
        print(f"  OK '{q}' -> {d[0]['title']} ({d[0]['posting_count']} jobs)")
    else:
        print(f"  FAIL '{q}': {e}")
        issues.append(f"Career search empty for '{q}'")

# 4. Three new feature endpoints
d, e = check("transition", f"{BASE}/features/career-transition-path/1032?min_overlap=0.2")
if d and d.get("paths"):
    print(f"\nCareer Transition: OK - {len(d['paths'])} paths from {d['source_title']}")
else:
    print(f"\nCareer Transition: FAIL {e}")
    issues.append("Career transition path broken")

d, e = check("priority", f"{BASE}/features/skill-gap-priority", "POST",
    {"career_id": 1024, "candidate_skills": ["python","sql"]})
if d and d.get("ranked_skills"):
    print(f"Skill Gap Priority: OK - {d['total_missing']} missing skills for {d['career_title']}")
else:
    print(f"Skill Gap Priority: FAIL {e}")
    issues.append("Skill gap priority broken")

# 5. Salary check
import sqlite3
conn = sqlite3.connect("data/skillgraph.db")
row = conn.execute("SELECT MIN(salary_min)/100000.0, AVG(salary_max)/100000.0 FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'").fetchone()
print(f"\nSalary check Bengaluru FullStack: min={row[0]:.1f} avg_max={row[1]:.1f} LPA")
if row[0] < 7.0:
    issues.append("Salary floor still below 7 LPA")
conn.close()

# 6. Frontend build
if Path("frontend/dist/index.html").exists():
    print("Frontend build: OK")
else:
    print("Frontend build: MISSING")
    issues.append("Frontend not built")

# 7. Tests
print("\n--- Running tests ---")
result = subprocess.run(["python","-m","pytest","backend/tests/","-q","--tb=no","--no-header"],
    capture_output=True, text=True, cwd=".", timeout=90)
last_line = result.stdout.strip().split('\n')[-1] if result.stdout.strip() else "no output"
print(f"Tests: {last_line}")
if "failed" in last_line:
    issues.append(f"Tests failing: {last_line}")

print(f"\n{'='*50}")
if issues:
    print(f"ISSUES TO FIX ({len(issues)}):")
    for i in issues:
        print(f"  - {i}")
else:
    print("ALL CHECKS PASSED — nothing remaining!")
print("="*50)
