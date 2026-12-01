import sqlite3
import pandas as pd
import json
from pathlib import Path

print("=" * 60)
print("DATABASE AUDIT")
print("=" * 60)
conn = sqlite3.connect('data/skillgraph.db')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print("Tables:", tables)
for t in tables:
    cnt = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {cnt} rows")

print("\n--- Sample job_postings ---")
df_jobs = pd.read_sql("SELECT * FROM job_postings LIMIT 5", conn)
print(df_jobs[['id','title','company','location','posted_date']].to_string())

print("\n--- Location distribution ---")
df_locs = pd.read_sql("SELECT normalized_location, COUNT(*) as cnt FROM job_postings GROUP BY normalized_location ORDER BY cnt DESC LIMIT 20", conn)
print(df_locs.to_string())

print("\n--- Skill demand observations ---")
df_obs = pd.read_sql("SELECT period_start, COUNT(*) as cnt FROM skill_demand_observations GROUP BY period_start ORDER BY period_start", conn)
print(df_obs.to_string())

print("\n--- Model evaluation runs ---")
df_evals = pd.read_sql("SELECT * FROM model_evaluation_runs", conn)
print(df_evals.to_string())

print("\n--- Pipeline runs ---")
df_pipe = pd.read_sql("SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 10", conn)
print(df_pipe[['id','stage','status','records_processed','records_output']].to_string())

conn.close()

print("\n" + "=" * 60)
print("PARQUET DATA AUDIT")
print("=" * 60)
df = pd.read_parquet('data/interim/cleaned_postings.parquet')
print(f"Shape: {df.shape}")
print(f"Columns: {list(df.columns)}")
print(f"\nLocation samples (first 20):")
print(df['location'].dropna().unique()[:20].tolist())
print(f"\nlisted_time samples:")
print(df['listed_time'].dropna()[:5].tolist())
print(f"\ntitle samples:")
print(df['title'].dropna().unique()[:10].tolist())
print(f"\nNull counts:")
print(df.isnull().sum().to_string())

print("\n" + "=" * 60)
print("RAW DATA FILES")
print("=" * 60)
for p in Path('data').rglob('*'):
    if p.is_file() and p.suffix in ['.csv','.parquet','.txt','.json']:
        size = p.stat().st_size
        print(f"  {p} ({size/1024:.1f} KB)")

print("\n" + "=" * 60)
print("ONET FILES")
print("=" * 60)
onet_dir = Path('data/raw/onet')
if onet_dir.exists():
    for f in onet_dir.iterdir():
        print(f"  {f.name} ({f.stat().st_size/1024:.0f} KB)")
        if f.suffix == '.txt':
            try:
                df_o = pd.read_csv(f, sep='\t', nrows=3)
                print(f"    cols: {list(df_o.columns)}")
            except:
                pass
else:
    print("  ONET dir missing")
