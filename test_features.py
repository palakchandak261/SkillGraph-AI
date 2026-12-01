import urllib.request, json, time
time.sleep(2)

BASE = "http://localhost:8000/api"

# Test 1: Emerging Skill Radar
print("=== EMERGING SKILL RADAR ===")
with urllib.request.urlopen(f"{BASE}/analytics/emerging?limit=10", timeout=20) as r:
    d = json.loads(r.read())
print(f"Skills returned: {len(d)}")
for s in d[:6]:
    print(f"  {s['skill_name']:<25} trend={s['trend_direction']:<10} growth={s['annualised_growth_pct']:+6.1f}%/yr periods={s['data_periods']:2} conf={s['confidence']}")

# Test 2: Career Transition Path (Data Analyst id=1032)
print("\n=== CAREER TRANSITION GRAPH ===")
url = f"{BASE}/features/career-transition-path/1032?min_overlap=0.2&max_hops=3"
with urllib.request.urlopen(url, timeout=30) as r:
    d = json.loads(r.read())
print(f"Source: {d['source_title']}")
print(f"Paths found: {d['total_paths_found']}")
for p in d['paths'][:5]:
    path_titles = " -> ".join(n['title'] for n in p['nodes'])
    print(f"  [{p['hops']} hop, {p['total_transfer_pct']}% transfer] {path_titles}")

# Test 3: Skill Gap Priority Score (Data Scientist = career 1024)
print("\n=== SKILL GAP PRIORITY SCORE ===")
body = json.dumps({"career_id": 1024, "candidate_skills": ["python", "sql", "git"]}).encode()
req = urllib.request.Request(
    f"{BASE}/features/skill-gap-priority",
    data=body, headers={"Content-Type": "application/json"}, method="POST"
)
with urllib.request.urlopen(req, timeout=20) as r:
    d = json.loads(r.read())
print(f"Career: {d['career_title']}")
print(f"Missing skills: {d['total_missing']}")
print(f"Formula: {d['formula_explanation'][:100]}...")
for s in d['ranked_skills'][:5]:
    fb = s['factor_breakdown']
    print(f"  #{s['priority_rank']} {s['skill_name']:<30} score={s['composite_score']:5.1f}/100")
    print(f"     D={fb['demand_frequency']['contribution_pts']}pts I={fb['onet_importance']['contribution_pts']}pts F={fb['forecast_momentum']['contribution_pts']}pts G={fb['graph_connectivity']['contribution_pts']}pts")
    print(f"     trend={s['forecast_trend']}  reasoning: {s['reasoning'][:60]}")
