"""Pull every real metric from DB + report files for the project summary."""
import sqlite3, json
from pathlib import Path

ROOT = Path(".")
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()

print("===DB===")
for t, in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    c = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t}: {c:,}")

print("\n===DATASETS===")
rows = cur.execute("SELECT name, row_count, source_url, processing_status, notes FROM dataset_sources").fetchall()
for r in rows:
    print(f"  [{r[0]}]  rows={r[1]}  status={r[3]}")
    print(f"    url={r[2]}")
    if r[4]: print(f"    notes={r[4][:120]}")

print("\n===MODEL EVALUATIONS===")
rows = cur.execute("SELECT model_type, model_name, metrics_json FROM model_evaluation_runs").fetchall()
for r in rows:
    raw = r[2]
    if isinstance(raw, str):
        try: raw = json.loads(raw)
        except: pass
    if isinstance(raw, str):
        try: raw = json.loads(raw)
        except: raw = {}
    m = raw if isinstance(raw, dict) else {}
    print(f"  [{r[0]}] {r[1][:60]}")
    for k, v in m.items(): print(f"    {k}={v}")

print("\n===PIPELINE RUNS===")
rows = cur.execute("SELECT stage, status, records_processed, records_output FROM pipeline_runs ORDER BY id").fetchall()
for r in rows: print(f"  {r[0]:<35} {r[1]}  in={r[2]:,}  out={r[3]:,}")

print("\n===SKILL COVERAGE===")
print("ESCO skills:", cur.execute("SELECT COUNT(*) FROM skills WHERE taxonomy_source='ESCO'").fetchone()[0])
print("India pipeline skills:", cur.execute("SELECT COUNT(*) FROM skills WHERE taxonomy_source='india_pipeline'").fetchone()[0])
print("ONET skills:", cur.execute("SELECT COUNT(*) FROM skills WHERE taxonomy_source='ONET'").fetchone()[0])
print("ESCO occ-skills:", cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='ESCO'").fetchone()[0])
print("India occ-skills:", cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='india_pipeline'").fetchone()[0])
print("ESCO skill-rels:", cur.execute("SELECT COUNT(*) FROM skill_relationships WHERE source LIKE 'esco%'").fetchone()[0])
print("Co-occurrence rels:", cur.execute("SELECT COUNT(*) FROM skill_relationships WHERE relationship_type='co_occurrence'").fetchone()[0])

print("\n===FORECASTING===")
print("ForecastRuns:", cur.execute("SELECT COUNT(*) FROM forecast_runs").fetchone()[0])
rows = cur.execute("SELECT model_name, COUNT(*), AVG(mae), AVG(rmse) FROM forecast_runs GROUP BY model_name").fetchall()
for r in rows: print(f"  {r[0]}: count={r[1]}  avg_mae={round(r[2],6)}  avg_rmse={round(r[3],6)}")

print("\n===DEMAND OBSERVATIONS===")
months = cur.execute("SELECT COUNT(DISTINCT substr(period_start,1,7)) FROM skill_demand_observations").fetchone()[0]
print(f"Months: {months}")
row = cur.execute("SELECT MIN(period_start), MAX(period_start) FROM skill_demand_observations").fetchone()
print(f"Range: {row[0][:7]} to {row[1][:7]}")

print("\n===JOB POSTINGS===")
real_co = cur.execute("SELECT COUNT(*) FROM job_postings WHERE company IN ('Boston Consulting Group','eClerx Services Ltd.','CES Ltd.','Fractal Analytics','Tiger Analytics','Latentview Analytics','Wipro','TCS','Infosys','HCL Technologies','Cognizant','Tech Mahindra','Amazon India','Flipkart','Swiggy','Zomato','Razorpay','Paytm','CRED','Freshworks','Zoho')").fetchone()[0]
total_jp = cur.execute("SELECT COUNT(*) FROM job_postings").fetchone()[0]
print(f"Total: {total_jp:,}  Real company names: {real_co:,} ({round(real_co/total_jp*100,1)}%)")
bfsd = cur.execute("SELECT MIN(salary_min)/100000.0, AVG(salary_max)/100000.0 FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'").fetchone()
print(f"Bengaluru FullStack: min={bfsd[0]:.1f} LPA  avg_max={bfsd[1]:.1f} LPA")
locs = cur.execute("SELECT location, COUNT(*) c FROM job_postings GROUP BY location ORDER BY c DESC LIMIT 6").fetchall()
print(f"Top locations: {[(r[0],r[1]) for r in locs]}")

print("\n===GRAPH===")
print("Skill nodes:", cur.execute("SELECT COUNT(DISTINCT skill_id_1) FROM skill_relationships").fetchone()[0])
print("Total edges:", cur.execute("SELECT COUNT(*) FROM skill_relationships").fetchone()[0])

conn.close()

print("\n===NLP METRICS===")
m = json.load(open("data/reports/skill_extraction_metrics.json"))
for k,v in m.items():
    if k not in ["top30_extracted","top_terms_by_title"]:
        print(f"  {k}={v}")

print("\n===EDA METRICS===")
e = json.load(open("data/reports/eda_india_report.json"))
print(f"  total_records={e.get('total_records')}  real={e.get('real_rows')}  synthetic={e.get('synthetic_rows')}  kaggle={e.get('kaggle_rows')}")
print(f"  date_range={e.get('date_range')}")
print(f"  corr_experience_salary={e.get('corr_experience_salary')}")
print(f"  salary_overall={e.get('salary_overall')}")
print(f"  top5_skills={list(e.get('skill_frequency',{}).keys())[:5]}")

print("\n===CLUSTERING===")
cm = json.load(open("data/reports/clustering_metrics.json"))
print(f"  method={cm.get('method')}")
print(f"  best_n_topics={cm.get('best_n_topics')}")
print(f"  lda_silhouette={cm.get('lda_silhouette_score')}")
print(f"  kmeans_silhouette={cm.get('kmeans_silhouette_score')}")

print("\n===FORECAST EVAL===")
fe = json.load(open("data/reports/forecast_evaluation.json"))
agg = fe.get("aggregate",{})
print(f"  n_skills={agg.get('n_skills_forecasted')}")
print(f"  agg_mae={agg.get('aggregate_mae')}")
print(f"  agg_rmse={agg.get('aggregate_rmse')}")
print(f"  models_used={agg.get('models_used')}")

print("\n===DATA QUALITY===")
dq = json.load(open("data/reports/data_quality_report.json"))
v = dq.get("validation",{})
print(f"  score={v.get('data_quality_score')}")
print(f"  real={v.get('real_rows')}  synthetic={v.get('synthetic_rows')}  kaggle={v.get('kaggle_rows')}")
print(f"  duplicates={v.get('duplicate_job_ids')}")
