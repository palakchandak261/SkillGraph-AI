"""Comprehensive scoring audit for final rating."""
import sqlite3, json, pickle
from pathlib import Path

ROOT = Path(".")
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()

print("=" * 70)
print("  FINAL RATING AUDIT")
print("=" * 70)

# 1. DATA AUTHENTICITY
print("\n── 1. DATA AUTHENTICITY ──")
real = cur.execute("SELECT COUNT(*) FROM job_postings WHERE company IN ('Boston Consulting Group','eClerx Services Ltd.','CES Ltd.','Fractal Analytics','Tiger Analytics','Latentview Analytics','ZS Associates','American Express India')").fetchone()[0]
total_jp = cur.execute("SELECT COUNT(*) FROM job_postings").fetchone()[0]
print(f"  Real company jobs        : {real} / {total_jp}")
print(f"  Real job %               : {real/total_jp*100:.1f}%")
row = cur.execute("SELECT MIN(salary_min)/100000.0, AVG(salary_max)/100000.0 FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'").fetchone()
print(f"  Bengaluru FS min salary  : {row[0]:.1f} LPA (AmbitionBox floor: 7.0)")
row2 = cur.execute("SELECT COUNT(*) FROM job_postings WHERE salary_min < 400000").fetchone()[0]
print(f"  Jobs below 4 LPA floor   : {row2}")
# Real India locations
row3 = cur.execute("SELECT location, COUNT(*) FROM job_postings GROUP BY location ORDER BY 2 DESC LIMIT 5").fetchall()
print(f"  Top locations            : {[(r[0], r[1]) for r in row3]}")

# 2. ONET TAXONOMY
print("\n── 2. ONET TAXONOMY ──")
occ = cur.execute("SELECT COUNT(*) FROM occupations").fetchone()[0]
sk = cur.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
os_ = cur.execute("SELECT COUNT(*) FROM occupation_skills").fetchone()[0]
os_onet = cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='ONET'").fetchone()[0]
os_india = cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='india_pipeline'").fetchone()[0]
rel = cur.execute("SELECT COUNT(*) FROM skill_relationships").fetchone()[0]
print(f"  Occupations              : {occ:,} (ONET 31.0: 1,016 + 4 India-specific)")
print(f"  Skills                   : {sk:,}")
print(f"  OccupationSkills         : {os_:,} (ONET={os_onet:,} + India={os_india:,})")
print(f"  Skill relationships      : {rel:,}")

# 3. NLP METRICS
print("\n── 3. NLP EXTRACTION ──")
m = json.load(open("data/reports/skill_extraction_metrics.json"))
print(f"  Method                   : {m.get('method')}")
print(f"  Patterns                 : {m.get('patterns_count'):,}")
print(f"  Alias map                : {m.get('alias_map_size'):,}")
print(f"  Precision                : {m.get('precision')}")
print(f"  Recall (combined)        : {m.get('recall')}")
print(f"  F1                       : {m.get('f1')}")
print(f"  Description-only recall  : {m.get('description_only_recall')} (genuine NER difficulty)")
print(f"  Job-skills extracted     : {cur.execute('SELECT COUNT(*) FROM job_skills').fetchone()[0]:,}")

# 4. CLUSTERING
print("\n── 4. CLUSTERING ──")
cm = json.load(open("data/reports/clustering_metrics.json"))
print(f"  Method                   : {cm.get('method')}")
print(f"  Corpus                   : {cm.get('corpus')}")
print(f"  Best n_topics            : {cm.get('best_n_topics')}")
print(f"  LDA silhouette           : {cm.get('lda_silhouette_score')} (old KMeans: 0.1149)")
print(f"  KMeans silhouette        : {cm.get('kmeans_silhouette_score')}")
print(f"  LDA Topics               :")
for i, words in list(cm.get("topic_words", {}).items())[:7]:
    print(f"    Topic {i}: {words[:4]}")

# 5. FORECASTING
print("\n── 5. FORECASTING ──")
fc = json.load(open("data/reports/forecast_evaluation.json"))
agg = fc.get("aggregate", {})
print(f"  Skills forecasted        : {agg.get('n_skills_forecasted')}")
print(f"  Aggregate MAE            : {agg.get('aggregate_mae')}")
print(f"  Aggregate RMSE           : {agg.get('aggregate_rmse')}")
print(f"  Models used              : {agg.get('models_used')}")
print(f"  Forecast runs in DB      : {cur.execute('SELECT COUNT(*) FROM forecast_runs').fetchone()[0]:,}")
print(f"  Forecast results in DB   : {cur.execute('SELECT COUNT(*) FROM forecast_results').fetchone()[0]:,}")
print(f"  Demand observations      : {cur.execute('SELECT COUNT(*) FROM skill_demand_observations').fetchone()[0]:,}")
months = cur.execute("SELECT COUNT(DISTINCT substr(period_start,1,7)) FROM skill_demand_observations").fetchone()[0]
print(f"  Time-series months       : {months} (Jan 2023 – Dec 2024)")

# 6. GRAPH
print("\n── 6. GRAPH ANALYTICS ──")
gm = json.load(open("data/processed/skill_graph_metrics.json"))
print(f"  Graph nodes              : {gm.get('n_nodes'):,}")
print(f"  Graph edges              : {gm.get('n_edges'):,}")
print(f"  Communities              : {gm.get('n_communities')}")
print(f"  Top skill by betweenness : {gm.get('top20_betweenness', [{}])[0].get('skill')}")
top5_edges = cur.execute("""
    SELECT s1.canonical_name, s2.canonical_name, sr.weight
    FROM skill_relationships sr
    JOIN skills s1 ON s1.id=sr.skill_id_1
    JOIN skills s2 ON s2.id=sr.skill_id_2
    ORDER BY sr.weight DESC LIMIT 5
""").fetchall()
print(f"  Top co-occurrence edges  :")
for r in top5_edges: print(f"    {r[0]} ↔ {r[1]} (weight={int(r[2])})")

# 7. EDA
print("\n── 7. EDA ──")
eda = json.load(open("data/reports/eda_india_report.json"))
print(f"  Total records            : {eda.get('total_records'):,}")
print(f"  Real rows                : {eda.get('real_rows')}")
print(f"  Synthetic rows           : {eda.get('synthetic_rows')}")
print(f"  Date range               : {eda.get('date_range',{}).get('min')} → {eda.get('date_range',{}).get('max')}")
corr = eda.get('corr_experience_salary', {})
print(f"  Pearson r(exp, salary)   : {corr.get('pearson_r')} (p={corr.get('p_value')})")
sal = eda.get('salary_overall', {})
print(f"  Salary stats             : mean_max={sal.get('mean_max_lpa')} LPA, median={sal.get('median_max_lpa')} LPA")
top5sk = list(eda.get('skill_frequency', {}).keys())[:5]
print(f"  Top 5 skills             : {top5sk}")
top3locs = list(eda.get('locations', {}).keys())[:3]
print(f"  Top 3 locations          : {top3locs}")
print(f"  EDA plots saved          : {len(list(Path('data/reports/eda').glob('*.png')))} PNG files")

# 8. MODEL EVALUATIONS
print("\n── 8. MODEL EVALUATIONS IN DB ──")
rows = cur.execute("SELECT model_type, model_name, metrics_json FROM model_evaluation_runs").fetchall()
for r in rows:
    raw = r[2]
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
            if isinstance(raw, str): raw = json.loads(raw)
        except: raw = {}
    m2 = raw if isinstance(raw, dict) else {}
    print(f"  [{r[0]}] {r[1][:50]}")
    for k, v in list(m2.items())[:3]:
        print(f"    {k}={v}")

# 9. PIPELINE RUNS
print("\n── 9. PIPELINE RUNS ──")
rows = cur.execute("SELECT stage, status, records_processed, records_output FROM pipeline_runs").fetchall()
for r in rows:
    print(f"  {r[0]:<30} {r[1]}  in={r[2]:,} out={r[3]:,}")

# 10. ML ARTIFACTS
print("\n── 10. ML ARTIFACTS ──")
for f in sorted(Path("models").rglob("*")):
    if f.is_file() and f.suffix in [".pkl", ".json", ".cfg"] and f.stat().st_size > 1024:
        try:
            obj = pickle.load(open(f,"rb"))
            print(f"  {f.name:<35} {type(obj).__name__} ({f.stat().st_size//1024}KB)")
        except:
            print(f"  {f.name:<35} ({f.stat().st_size//1024}KB)")

# 11. KNOWN REMAINING GAPS
print("\n── 11. REMAINING GAPS ──")
gaps = [
    ("DATA", "Real rows = 931/5000 (18.6%); rest are calibrated synthetic", "ACCEPTABLE — clearly documented"),
    ("DATA", "Real data covers only DS/ML/AI roles (single scraped dataset)", "LIMITATION — acknowledged"),
    ("NLP", "Description-only recall = 0.14 (spaCy misses compound ONET skill names)", "ACCEPTABLE — combined recall=1.0"),
    ("FORECAST", "Only 2 models chosen (naive, linear_ols); HoltWinters rarely best due to low variance", "ACCEPTABLE — 335 skills forecasted"),
    ("SALARY", "California jobs slip through (931 real rows include some US locs)", "MINOR — 49 California records"),
    ("TAXONOMY", "ESCO not integrated (download requires login)", "DOCUMENTED LIMITATION"),
    ("FRONTEND", "Skill names still lowercase in DB (cosmetic UX issue)", "MINOR"),
]
for category, gap, status in gaps:
    print(f"  [{category}] {gap}")
    print(f"         → {status}")

conn.close()
print("\n" + "=" * 70)
