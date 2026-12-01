import pandas as pd
from pathlib import Path

# The 504MB LinkedIn postings dataset already in project
p1 = Path("data/raw/india_jobs/postings.csv/postings.csv")
print("=== LinkedIn postings.csv (504MB) ===")
df = pd.read_csv(p1, low_memory=False, nrows=10000)
print(f"Columns: {list(df.columns)}")
print(f"Sample rows (nrows=10000): {len(df)}")
print(f"Locations: {df['location'].dropna().unique()[:10].tolist()}")
print(f"Currency dist: {df['currency'].value_counts().head(5).to_dict()}")

# Check for India locations
india = df[df['location'].str.contains('India|Bengaluru|Mumbai|Pune|Delhi|Hyderabad|Chennai|Noida|Bangalore', case=False, na=False)]
print(f"India rows in first 10K: {len(india)}")

# Check date range
df['listed_dt'] = pd.to_numeric(df['listed_time'], errors='coerce')
print(f"listed_time sample: {df['listed_time'].dropna()[:3].tolist()}")
print(f"max_salary stats: {df['max_salary'].describe()}")
print(f"skills_desc non-null: {df['skills_desc'].notna().sum()}")
print(f"Sample skills_desc: {df['skills_desc'].dropna().iloc[0][:200] if df['skills_desc'].notna().any() else 'none'}")

# Full row count
print(f"\nCounting total rows in full CSV...")
total = sum(1 for _ in open(p1, encoding='utf-8', errors='replace')) - 1
print(f"Total rows: {total:,}")

# India rows in full dataset
print("Scanning for India locations...")
india_count = 0
chunk_size = 50000
for chunk in pd.read_csv(p1, low_memory=False, chunksize=chunk_size, usecols=['location','currency']):
    india_count += chunk['location'].str.contains('India|Bengaluru|Mumbai|Pune|Delhi|Hyderabad|Chennai|Noida|Bangalore|Kolkata', case=False, na=False).sum()
print(f"India location rows: {india_count:,}")

# Download the selected columns version if present
dl = Path.home() / "Downloads"
for f in sorted(dl.iterdir()):
    if 'posting' in f.name.lower() and f.suffix == '.csv':
        print(f"\nFound in Downloads: {f.name} ({f.stat().st_size//1024}KB)")
        df2 = pd.read_csv(f, nrows=3)
        print(f"Columns: {list(df2.columns)}")
        print(f"Sample:\n{df2.head(2).to_string()}")
