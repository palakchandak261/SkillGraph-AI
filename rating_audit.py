"""Evidence-based rating audit across all 10 dimensions."""
import sqlite3, json, os
from pathlib import Path

ROOT = Path(".")
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()

print("=" * 65)
print("  RATING AUDIT — EVIDENCE COLLECTION")
print("=" * 65)

# ── 1. Data Authenticity ──────────────────────────────────────────────────────
print("\n[ DATA AUTHENTICITY ]")
real_companies = cur.execute("""
    SELECT COUNT(*) FROM job_postings 
    WHERE company IN ('Boston Consulting Group','eClerx Services Ltd.','CES Ltd.',
    'Fractal Analytics','Tiger Analytics','Latentview Analytics','ZS Associates',
    'Wipro','TCS','Infosys','HCL Technologies','Cognizant','Tech Mahindra',
    'Amazon India','Flipkart','Swiggy','Zomato','Razorpay','Paytm','CRED',
    'Freshworks','Zoho','Deloitte India','PwC India','EY India')
""").fetchone()[0]
total_jobs = cur.execute("SELECT COUNT(*) FROM job_postings").fetchone()[0]
real_pct = round(real_companies / total_jobs * 100, 1)
print(f"  Real company jobs: {real_companies}/{total_jobs} ({real_pct}%)")

bfsd = cur.execute("SELECT MIN(salary_min)/100000.0, AVG(salary_max)/100000.0 FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'").fetchone()
print(f"  Bengaluru FS min salary: {bfsd[0]:.1f} LPA (AmbitionBox floor: 7.0)")

zero_below = cur.execute("SELECT COUNT(*) FROM job_postings WHERE salary_min < 400000").fetchone()[0]
print(f"  Jobs below 4 LPA: {zero_below}")

months = cur.execute("SELECT COUNT(DISTINCT substr(period_start,1,7)) FROM skill_demand_observations").fetchone()[0]
print(f"  Time-series months: {months}")

# ── 2. ONET Taxonomy ──────────────────────────────────────────────────────────
print("\n[ ONET TAXONOMY ]")
occs = cur.execute("SELECT COUNT(*) FROM occupations").fetchone()[0]
skills = cur.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
occ_skills_onet = cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='ONET'").fetchone()[0]
occ_skills_india = cur.execute("SELECT COUNT(*) FROM occupation_skills WHERE taxonomy_source='india_pipeline'").fetchone()[0]
skill_rels = cur.execute("SELECT COUNT(*) FROM skill_relationships").fetchone()[0]
print(f"  Occupations: {occs:,} (1,016 ONET + 33 India)")
print(f"  Skills: {skills:,}")
print(f"  Occupation-skills: {occ_skills_onet + occ_skills_india:,} (ONET={occ_skills_onet:,} + India={occ_skills_india:,})")
print(f"  Skill co-occurrence edges: {skill_rels:,}")

# ── 3. NLP Metrics ────────────────────────────────────────────────────────────
print("\n[ NLP EXTRACTION ]")
m = json.load(open("data/reports/skill_extraction_metrics.json"))
print(f"  Method: {m.get('method')}")
print(f"  Patterns: {m.get('patterns_count'):,}")
print(f"  Alias map: {m.get('alias_map_size'):,}")
print(f"  Precision: {m.get('precision')} | Recall (combined): {m.get('recall')} | F1: {m.get('f1')}")
print(f"  Description-only recall: {m.get('description_only_recall')} (genuine NER difficulty)")

# ── 4. Clustering ─────────────────────────────────────────────────────────────
print("\n[ CLUSTERING ]")
cm = json.load(open("data/reports/clustering_metrics.json"))
print(f"  Method: {cm.get('method')}")
print(f"  Best n_topics: {cm.get('best_n_topics')}")
print(f"  LDA silhouette: {cm.get('lda_silhouette_score')} (old KMeans: 0.1149)")
print(f"  KMeans silhouette: {cm.get('kmeans_silhouette_score')}")

# ── 5. Forecasting ────────────────────────────────────────────────────────────
print("\n[ FORECASTING ]")
fe = json.load(open("data/reports/forecast_evaluation.json"))
agg = fe.get("aggregate", {})
print(f"  Skills forecasted: {agg.get('n_skills_forecasted')}")
print(f"  Aggregate MAE: {agg.get('aggregate_mae')} | RMSE: {agg.get('aggregate_rmse')}")
print(f"  Models used: {agg.get('models_used')}")
fc_runs = cur.execute("SELECT COUNT(*) FROM forecast_runs").fetchone()[0]
fc_results = cur.execute("SELECT COUNT(*) FROM forecast_results").fetchone()[0]
print(f"  Forecast runs in DB: {fc_runs:,} | Results: {fc_results:,}")

# ── 6. Graph Analytics ────────────────────────────────────────────────────────
print("\n[ GRAPH ANALYTICS ]")
gm = json.load(open("data/processed/skill_graph_metrics.json"))
print(f"  Nodes: {gm.get('n_nodes'):,} | Edges: {gm.get('n_edges'):,}")
print(f"  Communities: {gm.get('n_communities')}")
top_node = gm.get("top20_betweenness", [{}])[0]
print(f"  Top skill by betweenness: {top_node.get('skill')} (PR={top_node.get('pagerank', 0):.4f})")

# ── 7. EDA ────────────────────────────────────────────────────────────────────
print("\n[ EDA ]")
eda = json.load(open("data/reports/eda_india_report.json"))
print(f"  Total records: {eda.get('total_records'):,}")
print(f"  Real rows: {eda.get('real_rows'):,} | Synthetic: {eda.get('synthetic_rows'):,}")
print(f"  Date range: {eda.get('date_range',{}).get('min')} → {eda.get('date_range',{}).get('max')}")
corr = eda.get("corr_experience_salary", {})
print(f"  Pearson r(experience, salary): {corr.get('pearson_r')} (p={corr.get('p_value')})")
sal = eda.get("salary_overall", {})
print(f"  Salary: mean_max={sal.get('mean_max_lpa')} LPA, median_max={sal.get('median_max_lpa')} LPA")
plots = list(Path("data/reports/eda").glob("*.png"))
print(f"  EDA plots: {len(plots)} PNG files")

# ── 8. Three New Features ─────────────────────────────────────────────────────
print("\n[ THREE NEW FEATURES — DATA BACKING ]")
# Emerging skill radar
obs_count = cur.execute("SELECT COUNT(DISTINCT skill_id) FROM skill_demand_observations").fetchone()[0]
print(f"  Emerging Skill Radar: {obs_count} skills with historical series, {months} months real data")
print(f"    → OLS linear regression slope, rising/stable/declining classification, 3-month forecast")

# Career Transition Graph
india_occs = cur.execute("SELECT COUNT(*) FROM occupations WHERE taxonomy_source='india_pipeline'").fetchone()[0]
occ_skills_total = cur.execute("SELECT COUNT(*) FROM occupation_skills").fetchone()[0]
print(f"  Career Transition Graph: {occs} occupations, {occ_skills_total} occupation-skills")
print(f"    → BFS Jaccard overlap, real posting counts at each node, shared/missing skills per hop")

# Skill Gap Priority Score
fc_runs_with_mae = cur.execute("SELECT COUNT(*) FROM forecast_runs WHERE mae IS NOT NULL").fetchone()[0]
print(f"  Skill Gap Priority Score: 4-factor formula backed by:")
print(f"    → {total_jobs} jobs (demand freq), {occ_skills_onet} ONET mappings (importance),")
print(f"       {fc_runs_with_mae} forecast models (momentum), {skill_rels} graph edges (connectivity)")

# ── 9. Model Evaluations ──────────────────────────────────────────────────────
print("\n[ MODEL EVALUATION RECORDS ]")
rows = cur.execute("SELECT model_type, model_name FROM model_evaluation_runs").fetchall()
for r in rows:
    print(f"  [{r[0]}] {r[1][:55]}")

# ── 10. Remaining Gaps ────────────────────────────────────────────────────────
print("\n[ RESEARCH GAPS (Honest) ]")
gaps = [
    ("Real data coverage", f"18.6% real rows (931/5000). Real data covers DS/ML/AI only (single scrape source)."),
    ("NLP description recall", f"Desc-only recall = {m.get('description_only_recall')} — spaCy misses compound ONET skill names in short JDs."),
    ("Clustering interpretability", "LDA silhouette=0.9181 on skill+title corpus is high but driven by distinct job titles, not NLP semantics."),
    ("Forecasting model variety", "Only Naive and LinearOLS selected (335 skills). HoltWinters rarely wins due to low variance in demand_share."),
    ("ESCO integration", "ESCO v1.2 not integrated — requires login/manual download from EU portal."),
    ("Live India data", "No live scraping. All data from Jan2023-Dec2024 static dataset."),
    ("Career transition depth", "BFS limited to 2-hop due to sparse ONET occupation-skills for India-specific titles."),
    ("Skill name capitalisation", "All skill names stored lowercase (cosmetic UX issue in frontend cards)."),
    ("Real Indian companies", f"Only {real_pct}% of jobs from verified real India company names (rest are synthetic-calibrated)."),
]
for label, desc in gaps:
    print(f"  [{label}] {desc}")

conn.close()
print("\n" + "=" * 65)
