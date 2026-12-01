"""Quick status check of the entire project."""
import subprocess, sys, json
from pathlib import Path

ROOT = Path(__file__).parent

def check(label, fn):
    try:
        result = fn()
        print(f"  OK  {label}: {result}")
        return True
    except Exception as e:
        print(f"  FAIL {label}: {e}")
        return False

print("=== DATABASE ===")
import sqlite3
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
tables = {r[0]: cur.execute(f"SELECT COUNT(*) FROM {r[0]}").fetchone()[0]
          for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
for t,c in tables.items(): print(f"  {t}: {c}")
conn.close()

print("\n=== DATA FILES ===")
for p in sorted(ROOT.glob("data/**/*")):
    if p.is_file() and p.suffix in [".csv",".parquet",".json",".pkl",".png"]:
        print(f"  {p.relative_to(ROOT)} ({p.stat().st_size//1024}KB)")

print("\n=== BACKEND TEST ===")
sys.path.insert(0, str(ROOT))
try:
    from backend.app.main import app
    from backend.app.db.database import SessionLocal
    db = SessionLocal()
    from backend.app.db.models import Occupation, Skill, JobPosting, SkillDemandObservation, ForecastRun, SkillRelationship
    print(f"  Occupations: {db.query(Occupation).count()}")
    print(f"  Skills: {db.query(Skill).count()}")
    print(f"  JobPostings: {db.query(JobPosting).count()}")
    print(f"  DemandObs: {db.query(SkillDemandObservation).count()}")
    print(f"  ForecastRuns: {db.query(ForecastRun).count()}")
    print(f"  SkillRelationships: {db.query(SkillRelationship).count()}")
    
    # Check salary data
    sal = db.query(JobPosting).filter(JobPosting.salary_max != None).first()
    if sal:
        print(f"  Sample salary: {sal.salary_max} {sal.salary_currency} ({sal.location})")
    db.close()
    print("  Backend imports: OK")
except Exception as e:
    print(f"  Backend ERROR: {e}")

print("\n=== FRONTEND ===")
fe = ROOT / "frontend"
print(f"  package.json: {(fe / 'package.json').exists()}")
print(f"  node_modules: {(fe / 'node_modules').exists()}")
pages = list((fe / "src/pages").glob("*.tsx"))
print(f"  Pages ({len(pages)}): {[p.name for p in pages]}")

print("\n=== REPORT FILES ===")
for p in sorted((ROOT / "data/reports").rglob("*")):
    if p.is_file():
        print(f"  {p.name} ({p.stat().st_size//1024}KB)")

print("\n=== GROWTH RATE CHECK ===")
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
rows = cur.execute("""
    SELECT s.canonical_name, 
           MIN(o.demand_share) as first_share,
           MAX(o.demand_share) as last_share,
           COUNT(*) as periods
    FROM skill_demand_observations o
    JOIN skills s ON s.id = o.skill_id
    GROUP BY o.skill_id
    HAVING periods >= 5
    ORDER BY (MAX(o.demand_share) - MIN(o.demand_share)) / MIN(o.demand_share) DESC
    LIMIT 10
""").fetchall()
print("  Top growing skills (real data):")
for r in rows:
    growth = round((r[2]-r[1])/r[1]*100,1) if r[1]>0 else 0
    print(f"    {r[0]}: {growth}% ({r[3]} periods)")
conn.close()
