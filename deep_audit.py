"""Comprehensive project audit for honest scoring."""
import sqlite3, json, pickle, numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(".")

print("=" * 70)
print("  DEEP PROJECT AUDIT")
print("=" * 70)

# ── 1. Database ──────────────────────────────────────────────────────────────
print("\n[ 1 ] DATABASE CONTENT")
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
tables = {r[0]: cur.execute(f"SELECT COUNT(*) FROM {r[0]}").fetchone()[0]
          for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
for t, c in tables.items():
    print(f"  {t:<40} {c:>7,}")

# ── 2. Salary check – real INR ───────────────────────────────────────────────
print("\n[ 2 ] SALARY SAMPLE (should be INR, >100k)")
rows = cur.execute("SELECT title,location,salary_min,salary_max,salary_currency FROM job_postings LIMIT 5").fetchall()
for r in rows:
    print(f"  {r[1]:<18} {r[0]:<30} {r[2]:>12,.0f} – {r[3]:>12,.0f} {r[4]}")

# ── 3. Demand observations – 22 months? ─────────────────────────────────────
print("\n[ 3 ] DEMAND OBSERVATION MONTHS")
months = cur.execute("SELECT DISTINCT substr(period_start,1,7) FROM skill_demand_observations ORDER BY 1").fetchall()
print(f"  Months covered: {len(months)}  ({months[0][0]} to {months[-1][0]})")

# ── 4. Forecast – real MAE ───────────────────────────────────────────────────
print("\n[ 4 ] FORECAST RUNS (sample)")
rows = cur.execute("SELECT s.canonical_name, f.model_name, f.mae, f.rmse, f.mase FROM forecast_runs f JOIN skills s ON s.id=f.skill_id ORDER BY f.mae ASC LIMIT 8").fetchall()
for r in rows:
    print(f"  {r[0]:<25} {r[1]:<15} MAE={r[2]:.6f}  RMSE={r[3]:.6f}  MASE={r[4]:.4f}")

# ── 5. Model evaluations ──────────────────────────────────────────────────────
print("\n[ 5 ] MODEL EVALUATION RECORDS")
rows = cur.execute("SELECT model_type, model_name, metrics_json FROM model_evaluation_runs").fetchall()
for r in rows:
    raw = r[2]
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except:
            pass
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except:
            raw = {}
    m = raw if isinstance(raw, dict) else {}
    print(f"  [{r[0]}] {r[1]}")
    for k, v in m.items():
        print(f"    {k} = {v}")

# ── 6. Skill relationships ────────────────────────────────────────────────────
print("\n[ 6 ] SKILL RELATIONSHIPS")
cnt = cur.execute("SELECT COUNT(*) FROM skill_relationships").fetchone()[0]
top = cur.execute("""SELECT s1.canonical_name, s2.canonical_name, sr.weight
    FROM skill_relationships sr
    JOIN skills s1 ON s1.id=sr.skill_id_1
    JOIN skills s2 ON s2.id=sr.skill_id_2
    ORDER BY sr.weight DESC LIMIT 6""").fetchall()
print(f"  Total edges: {cnt:,}")
for r in top:
    print(f"  {r[0]:<25} ↔ {r[1]:<25}  weight={r[2]:.0f}")

# ── 7. Occupation coverage ────────────────────────────────────────────────────
print("\n[ 7 ] OCCUPATIONS (sample)")
rows = cur.execute("""SELECT o.title,
    (SELECT COUNT(*) FROM job_postings WHERE occupation_id=o.id) as jobs,
    (SELECT COUNT(*) FROM occupation_skills WHERE occupation_id=o.id) as skills
    FROM occupations o ORDER BY jobs DESC LIMIT 10""").fetchall()
for r in rows:
    print(f"  {r[0]:<35}  {r[1]:>5} jobs  {r[2]:>3} skills")

conn.close()

# ── 8. Data files ─────────────────────────────────────────────────────────────
print("\n[ 8 ] DATA ARTIFACTS")
for p in sorted(ROOT.rglob("data/**/*")):
    if p.is_file() and p.suffix in [".csv",".parquet",".pkl",".json",".png"]:
        print(f"  {str(p.relative_to(ROOT)):<60} {p.stat().st_size//1024:>6}KB")

# ── 9. ML model files ─────────────────────────────────────────────────────────
print("\n[ 9 ] ML MODEL FILES")
for p in sorted(ROOT.glob("models/*")):
    if p.is_file():
        try:
            obj = pickle.load(open(p,"rb"))
            print(f"  {p.name:<30} {type(obj).__name__}  ({p.stat().st_size//1024}KB)")
        except:
            print(f"  {p.name:<30} (unpicklable, {p.stat().st_size//1024}KB)")

# ── 10. EDA report check ──────────────────────────────────────────────────────
print("\n[ 10 ] EDA REPORT HIGHLIGHTS")
eda = json.load(open("data/reports/eda_india_report.json"))
print(f"  Total records: {eda['total_records']:,}")
print(f"  Date range: {eda['date_range']['min']} to {eda['date_range']['max']}")
print(f"  Top 5 skills: {list(eda['skill_frequency'].keys())[:5]}")
print(f"  Top 3 locations: {list(eda['locations'].keys())[:3]}")
sal = eda.get('salary_overall', {})
print(f"  Salary: mean_max={sal.get('mean_max_lpa', sal.get('max_lpa_mean','N/A'))} LPA, median_max={sal.get('median_max_lpa', sal.get('max_lpa_median','N/A'))} LPA")
print(f"  Corr (exp-salary): {eda.get('corr_experience_salary', eda.get('corr_experience_max_salary_max_lpa','N/A'))}")

eda2 = json.load(open("data/reports/eda_report.json"))
corr2 = eda2.get('corr_experience_salary', eda2.get('corr_experience_max_salary_max_lpa', {}))
print(f"  Pearson r = {corr2.get('pearson_r','N/A') if isinstance(corr2,dict) else corr2}")

# ── 11. Forecast evaluation ───────────────────────────────────────────────────
print("\n[ 11 ] FORECAST EVALUATION AGGREGATE")
fe = json.load(open("data/reports/forecast_evaluation.json"))
agg = fe.get("aggregate",{})
per = fe.get("per_skill_metrics",{})
print(f"  Skills forecasted: {agg.get('n_skills_forecasted')}")
print(f"  Aggregate MAE    : {agg.get('aggregate_mae')}")
print(f"  Aggregate RMSE   : {agg.get('aggregate_rmse')}")
maes = [v['mae'] for v in per.values()]
print(f"  MAE range        : {min(maes):.6f} – {max(maes):.6f}")
models = {}
for v in per.values():
    models[v['best_model']] = models.get(v['best_model'],0)+1
print(f"  Model usage      : {models}")

# ── 12. Skill extraction metrics ──────────────────────────────────────────────
print("\n[ 12 ] NLP SKILL EXTRACTION")
sem = json.load(open("data/reports/skill_extraction_metrics.json"))
c = sem.get("comparison_vs_skills_required",{})
print(f"  Vocabulary size: {sem.get('vocabulary_size')}")
print(f"  Precision={c.get('precision')}  Recall={c.get('recall')}  F1={c.get('f1')}")
print(f"  Top 5 regex skills: {list(sem.get('top30_regex_skills',{}).keys())[:5]}")

# ── 13. Clustering metrics ────────────────────────────────────────────────────
print("\n[ 13 ] CLUSTERING METRICS")
cm = json.load(open("data/reports/clustering_metrics.json"))
print(f"  Best k (elbow) : {cm['elbow_analysis']['best_k_by_silhouette']}")
print(f"  KMeans-8 silhouette: {cm['kmeans8']['silhouette_score']:.4f}")
print(f"  DBSCAN clusters: {cm['dbscan']['n_clusters']}, noise: {cm['dbscan']['n_noise_points']}")
print(f"  Cluster labels (k=8): {list(cm['kmeans8']['cluster_labels'].values())[:3]}")

# ── 14. What's NOT there ──────────────────────────────────────────────────────
print("\n[ 14 ] KNOWN LIMITATIONS")
limitations = [
    ("skill_names lowercase (not title case)", "Minor UX issue"),
    ("Synthetic India dataset, not real scraped postings", "Honestly documented"),
    ("Only 295 skills vs 8,828 in ONET (old DB cleared)", "ONET data not re-imported"),
    ("No ESCO integration", "Dataset was missing"),
    ("Forecast horizon = 2024-11 to 2025-04 (future)", "Correct — forecasts future"),
    ("Occupation count = 33 (India titles only)", "ONET occupations cleared in pipeline"),
    ("Co-occurrence edges built from synthetic jobs", "Structurally valid, synthetic source"),
    ("NLP Recall=0.088 (regex misses compound skills)", "Precision-focused extractor"),
    ("No real-time web scraping", "Documented limitation"),
]
for issue, note in limitations:
    print(f"  - {issue}")
    print(f"      ({note})")

print("\n" + "=" * 70)
print("  AUDIT COMPLETE")
print("=" * 70)
