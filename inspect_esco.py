"""Inspect all ESCO files and find Jobforce dataset."""
import pandas as pd
from pathlib import Path

ESCO = Path("data/raw/esco/ESCO dataset - v1.2.1 - classification - en - csv")

print("=" * 65)
print("  ESCO v1.2.1 FILES")
print("=" * 65)
for f in sorted(ESCO.iterdir()):
    try:
        df = pd.read_csv(f, nrows=3, low_memory=False)
        print(f"\n{f.name} ({f.stat().st_size//1024}KB, {len(open(f).readlines())-1} rows)")
        print(f"  Columns: {list(df.columns)}")
        print(f"  Sample: {df.iloc[0].to_dict() if len(df) > 0 else 'empty'}")
    except Exception as e:
        print(f"\n{f.name}: {e}")

# Search entire project for Jobforce
print("\n" + "=" * 65)
print("  SEARCHING FOR JOBFORCE DATASET")
print("=" * 65)
for p in Path(".").rglob("*"):
    if p.is_file() and "jobforce" in p.name.lower():
        print(f"  FOUND: {p} ({p.stat().st_size//1024}KB)")
        
# Also search for large CSVs that might be Jobforce
print("\nAll large CSV files:")
for p in sorted(Path(".").rglob("*.csv"), key=lambda x: -x.stat().st_size)[:15]:
    if p.stat().st_size > 10000:
        print(f"  {p} ({p.stat().st_size//1024}KB)")
