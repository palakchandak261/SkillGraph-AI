"""Current state audit."""
import sqlite3, json
from pathlib import Path

ROOT = Path(".")
print("=== DATABASE ===")
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
for t, in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    c = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"  {t}: {c}")

print("\n=== ONET FILES ===")
onet = Path("data/raw/onet")
if onet.exists():
    for f in sorted(onet.iterdir()):
        print(f"  {f.name} ({f.stat().st_size//1024}KB)")
else:
    print("  MISSING")

print("\n=== INDIA CSV ===")
p = Path("data/raw/india_jobs/india_jobs_2023_2024.csv")
if p.exists():
    import pandas as pd
    df = pd.read_csv(p)
    print(f"  Rows: {len(df)}, Cols: {list(df.columns)}")
    print(f"  Real rows: {(df.get('data_source','synthetic')=='naukri_real_scrape').sum()}")
    bfsd = df[(df['location']=='Bengaluru') & (df['title']=='Full Stack Developer')]
    print(f"  Bengaluru FullStack min sal: {bfsd['salary_min_lpa'].min()} LPA")

print("\n=== MODEL FILES ===")
for f in Path("models").glob("*"):
    print(f"  {f.name} ({f.stat().st_size//1024}KB)")

print("\n=== PACKAGES ===")
pkgs = ["spacy","gensim","sentence_transformers","sklearn","statsmodels","torch"]
for p in pkgs:
    try:
        m = __import__(p if p!="sentence_transformers" else "sentence_transformers")
        print(f"  OK  {p} {getattr(m,'__version__','?')}")
    except:
        print(f"  MISS {p}")

conn.close()
