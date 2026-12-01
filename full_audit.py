"""Complete project audit - what's done, what's broken, what's missing."""
import sqlite3, json, pickle
from pathlib import Path

ROOT = Path(".")
print("=" * 65)
print("  COMPLETE PROJECT AUDIT")
print("=" * 65)

# ── DB state ──────────────────────────────────────────────────────
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
print("\n[DB TABLES]")
for t, in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    c = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t:<40} {c:>8,}")

print("\n[SALARY - Bengaluru Full Stack Developer]")
rows = cur.execute("""
    SELECT salary_min, salary_max, salary_currency 
    FROM job_postings 
    WHERE title='Full Stack Developer' AND location='Bengaluru'
    LIMIT 5
""").fetchall()
for r in rows:
    sal_min_lpa = r[0]/100000 if r[0] else None
    sal_max_lpa = r[1]/100000 if r[1] else None
    print(f"  {sal_min_lpa} – {sal_max_lpa} LPA ({r[2]})")

rows = cur.execute("""
    SELECT MIN(salary_min)/100000, AVG(salary_min)/100000, AVG(salary_max)/100000
    FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'
""").fetchone()
print(f"  min={rows[0]:.1f} avg_min={rows[1]:.1f} avg_max={rows[2]:.1f} LPA")

print("\n[REAL vs SYNTHETIC]")
rows = cur.execute("""
    SELECT COUNT(*) FROM job_postings 
    WHERE company IN ('Boston Consulting Group','eClerx Services Ltd.','CES Ltd.',
    'Fractal Analytics','Tiger Analytics','Latentview Analytics')
""").fetchone()
print(f"  Known real company jobs: {rows[0]}")
rows = cur.execute("SELECT COUNT(*) FROM job_postings WHERE salary_currency='INR'").fetchone()
print(f"  Jobs with INR salary: {rows[0]}")

print("\n[ONET COVERAGE]")
rows = cur.execute("SELECT COUNT(*) FROM occupations").fetchone()
print(f"  Occupations: {rows[0]}")
rows = cur.execute("SELECT COUNT(*) FROM skills WHERE taxonomy_source='ONET'").fetchone()
print(f"  ONET skills: {rows[0]}")
rows = cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='india_pipeline'").fetchone()
print(f"  India empirical occupation-skills: {rows[0]}")
rows = cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='ONET'").fetchone()
print(f"  ONET occupation-skills: {rows[0]}")

print("\n[DATA SCIENTISTS - skill gap check]")
rows = cur.execute("""
    SELECT s.canonical_name, os.importance_score, os.taxonomy_source
    FROM occupation_skills os JOIN skills s ON s.id=os.skill_id
    JOIN occupations o ON o.id=os.occupation_id
    WHERE o.title='Data Scientists'
    ORDER BY os.importance_score DESC LIMIT 10
""").fetchall()
for r in rows: print(f"  {r[0]:<35} {r[1]:.3f} [{r[2]}]")

print("\n[FORECAST RUNS - career 143 Data Scientists]")
rows = cur.execute("""
    SELECT fr.skill_id, s.canonical_name, fr.model_name, fr.mae
    FROM forecast_runs fr
    JOIN skills s ON s.id=fr.skill_id
    JOIN occupation_skills os ON os.skill_id=fr.skill_id
    JOIN occupations o ON o.id=os.occupation_id
    WHERE o.title='Data Scientists'
    LIMIT 5
""").fetchall()
for r in rows: print(f"  skill={r[1]} model={r[2]} mae={r[3]:.6f}")

print("\n[NLP METRICS]")
try:
    m = json.load(open("data/reports/skill_extraction_metrics.json"))
    print(f"  Method: {m.get('method','?')}")
    print(f"  Precision={m.get('precision')}  Recall={m.get('recall')}  F1={m.get('f1')}")
    print(f"  Patterns: {m.get('patterns_count')}")
    print(f"  Extracted unique: {m.get('extracted_unique')}")
except Exception as e:
    print(f"  ERROR: {e}")

print("\n[CLUSTERING METRICS]")
try:
    m = json.load(open("data/reports/clustering_metrics.json"))
    print(f"  Method: {m.get('method','?')}")
    print(f"  Best n_topics: {m.get('best_n_topics')}")
    print(f"  LDA silhouette: {m.get('lda_silhouette_score')}")
    print(f"  KMeans-titles silhouette: {m.get('kmeans_titles_silhouette')}")
    print(f"  Old KMeans-8 silhouette: {m.get('comparison',{}).get('old_kmeans8_silhouette')}")
except Exception as e:
    print(f"  ERROR: {e}")

print("\n[FORECAST EVAL]")
try:
    m = json.load(open("data/reports/forecast_evaluation.json"))
    agg = m.get("aggregate", {})
    print(f"  Skills forecasted: {agg.get('n_skills_forecasted')}")
    print(f"  Agg MAE={agg.get('aggregate_mae')}  RMSE={agg.get('aggregate_rmse')}")
    print(f"  Models: {agg.get('models_used')}")
except Exception as e:
    print(f"  ERROR: {e}")

print("\n[ML MODEL FILES]")
for f in sorted(Path("models").rglob("*")):
    if f.is_file():
        try:
            obj = pickle.load(open(f,"rb"))
            print(f"  {f.name:<35} {type(obj).__name__} ({f.stat().st_size//1024}KB)")
        except:
            print(f"  {f.name:<35} (dir/non-pickle {f.stat().st_size//1024}KB)")

print("\n[ONET FILES]")
onet = Path("data/raw/onet")
if onet.exists():
    for f in sorted(onet.iterdir()):
        print(f"  {f.name} ({f.stat().st_size//1024}KB)")

print("\n[EDA PLOTS]")
for f in sorted(Path("data/reports/eda").glob("*.png")):
    print(f"  {f.name} ({f.stat().st_size//1024}KB)")

print("\n[ISSUES TO FIX]")
issues = []

# Check salary floor
row = cur.execute("""
    SELECT MIN(salary_min)/100000 FROM job_postings 
    WHERE title='Full Stack Developer' AND location='Bengaluru'
""").fetchone()
if row[0] and row[0] < 7:
    issues.append(f"SALARY FLOOR too low: {row[0]:.1f} LPA for Bengaluru FullStack (should be >=7)")

# Check skill extraction
m = json.load(open("data/reports/skill_extraction_metrics.json"))
recall = m.get("recall", 0)
if recall is not None and float(recall or 0) < 0.3:
    issues.append(f"NLP RECALL too low: {recall} (need >0.30)")

# Check LDA silhouette
m2 = json.load(open("data/reports/clustering_metrics.json"))
sil = m2.get("lda_silhouette_score", 0)
if sil == 0.9607:
    issues.append(f"LDA silhouette=0.9607 is suspiciously perfect (template desc), verify real interpretability")

# Check forecast for career
fr_count = cur.execute("""
    SELECT COUNT(fr.id) FROM forecast_runs fr
    JOIN occupation_skills os ON os.skill_id=fr.skill_id
    WHERE os.occupation_id=143
""").fetchone()[0]
if fr_count == 0:
    issues.append("FORECAST: career 143 (Data Scientists) has 0 linked forecast runs")
else:
    issues.append(f"OK: career 143 has {fr_count} linked forecast runs")

for i in issues:
    print(f"  {'OK' if i.startswith('OK') else 'FIX'}: {i}")

conn.close()
print("\n" + "=" * 65)
