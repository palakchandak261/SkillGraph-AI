import sqlite3
conn = sqlite3.connect('data/skillgraph.db')
cur = conn.cursor()

print("=== OCCUPATIONS (data/ml) ===")
rows = cur.execute("SELECT id,title,onet_code FROM occupations WHERE lower(title) LIKE '%data%' OR lower(title) LIKE '%machine%' OR lower(title) LIKE '%software%' LIMIT 15").fetchall()
for r in rows: print(r)

print("\n=== FORECAST RUNS ===")
rows = cur.execute("SELECT fr.skill_id, s.canonical_name, fr.model_name, fr.mae FROM forecast_runs fr JOIN skills s ON s.id=fr.skill_id LIMIT 5").fetchall()
for r in rows: print(r)

print("\n=== OCCUPATION 143 ===")
rows = cur.execute("SELECT id,title FROM occupations WHERE id=143").fetchone()
print("occ 143:", rows)
cnt = cur.execute("SELECT COUNT(id) FROM occupation_skills WHERE occupation_id=143").fetchone()
print("skills:", cnt)

print("\n=== SKILL GAP - career_service uses demand_percentage=importance*85 ===")
rows = cur.execute("SELECT skill_id, importance_score FROM occupation_skills WHERE occupation_id=143 LIMIT 5").fetchall()
for r in rows:
    sk = cur.execute(f"SELECT canonical_name FROM skills WHERE id={r[0]}").fetchone()
    print(f"  skill={sk[0] if sk else '?'} importance={r[1]}")

print("\n=== FORECAST ELIGIBLE CHECK ===")
# Career service checks posting_count >= 5
jobs_for_143 = cur.execute("SELECT COUNT(id) FROM job_postings WHERE occupation_id=143").fetchone()
print("Jobs for occ 143:", jobs_for_143)
# Also check occ_skill_ids for career trends
occ_skill_ids = cur.execute("SELECT skill_id FROM occupation_skills WHERE occupation_id=143 LIMIT 5").fetchall()
print("Occ skill ids:", [r[0] for r in occ_skill_ids])
if occ_skill_ids:
    sk_ids = [r[0] for r in occ_skill_ids]
    fr = cur.execute(f"SELECT skill_id,model_name,mae FROM forecast_runs WHERE skill_id IN ({','.join(map(str,sk_ids))}) LIMIT 3").fetchall()
    print("Forecast runs for those skills:", fr)

print("\n=== SKILL MATCHING ===")
# Check if 'python' (student input) matches occupation_skills
py_id = cur.execute("SELECT id FROM skills WHERE canonical_name='python'").fetchone()
print("python skill id:", py_id)
if py_id:
    occ_has_py = cur.execute(f"SELECT occupation_id FROM occupation_skills WHERE skill_id={py_id[0]} LIMIT 5").fetchall()
    print("Occupations with python:", occ_has_py)

conn.close()
