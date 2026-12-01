import sqlite3, json, os
from pathlib import Path

print("=== DATABASE STATE ===")
conn = sqlite3.connect('data/skillgraph.db')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
for t in tables:
    cnt = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {cnt}")

print("\n=== SAMPLE JOB POSTINGS ===")
rows = cur.execute("SELECT id,title,company,location,salary_min,salary_max,salary_currency,posted_date FROM job_postings LIMIT 5").fetchall()
for r in rows:
    print(r)

print("\n=== SAMPLE SKILLS ===")
rows = cur.execute("SELECT id,canonical_name,category,taxonomy_source FROM skills LIMIT 10").fetchall()
for r in rows:
    print(r)

print("\n=== DEMAND OBSERVATIONS SAMPLE ===")
rows = cur.execute("SELECT skill_id,period_start,posting_count,demand_share FROM skill_demand_observations ORDER BY posting_count DESC LIMIT 10").fetchall()
for r in rows:
    print(r)

print("\n=== FORECAST RUNS SAMPLE ===")
rows = cur.execute("SELECT id,skill_id,model_name,mae,rmse,mase FROM forecast_runs LIMIT 5").fetchall()
for r in rows:
    print(r)

print("\n=== MODEL EVALUATIONS ===")
rows = cur.execute("SELECT id,model_type,model_name,metrics_json FROM model_evaluation_runs").fetchall()
for r in rows:
    print(r)

print("\n=== PIPELINE RUNS ===")
rows = cur.execute("SELECT stage,status,records_processed,records_output FROM pipeline_runs").fetchall()
for r in rows:
    print(r)

conn.close()

print("\n=== DATA FILES ===")
for p in sorted(Path('data').rglob('*')):
    if p.is_file():
        sz = p.stat().st_size
        print(f"  {p} ({sz//1024}KB)")

print("\n=== MODEL FILES ===")
for p in sorted(Path('models').rglob('*')):
    if p.is_file():
        sz = p.stat().st_size
        print(f"  {p} ({sz//1024}KB)")

print("\n=== REPORT FILES ===")
for p in sorted(Path('data/reports').rglob('*')):
    if p.is_file():
        print(f"  {p} ({p.stat().st_size//1024}KB)")
