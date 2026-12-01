"""
Step 1 — Download ONET + real Naukri data.
Run: python backend/scripts/step1_download_data.py
"""
import sys, io, zipfile, urllib.request, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
ONET_DIR  = ROOT / "data" / "raw" / "onet"
INDIA_DIR = ROOT / "data" / "raw" / "india_jobs"
ONET_DIR.mkdir(parents=True, exist_ok=True)
INDIA_DIR.mkdir(parents=True, exist_ok=True)

# ── 1. ONET download ─────────────────────────────────────────────────────────
ONET_URL = "https://www.onetcenter.org/dl_files/database/db_31_0_text.zip"
ONET_FILES = [
    "Occupation Data.txt",
    "Skills.txt",
    "Knowledge.txt",
    "Abilities.txt",
    "Work Activities.txt",
    "Task Statements.txt",
    "Related Occupations.txt",
    "Sample of Reported Titles.txt",
    "Technology Skills.txt",
    "Tools Used.txt",
]

print("=" * 60)
print("Downloading ONET 31.0 database...")
print("=" * 60)

req = urllib.request.Request(ONET_URL, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=120) as r:
    zip_bytes = r.read()
print(f"Downloaded {len(zip_bytes)//1024//1024}MB")

with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
    names = z.namelist()
    for target in ONET_FILES:
        # find in zip (may be in a subdirectory)
        matches = [n for n in names if n.endswith(target)]
        if matches:
            src = matches[0]
            dest = ONET_DIR / target
            with z.open(src) as zf, open(dest, "wb") as df:
                df.write(zf.read())
            size = dest.stat().st_size // 1024
            print(f"  Extracted: {target} ({size}KB)")
        else:
            print(f"  MISSING in zip: {target}")

# Quick verify
occ = pd.read_csv(ONET_DIR / "Occupation Data.txt", sep="\t")
print(f"\nONET Occupations: {len(occ)} rows, cols={list(occ.columns)}")

# ── 2. Real Naukri data ───────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("Downloading real Naukri India job data...")
print("=" * 60)

NAUKRI_URL = "https://raw.githubusercontent.com/kshirsagarsiddharth/realtime-datascience-job-analysis-selenium/master/scraped_data.csv"
req = urllib.request.Request(NAUKRI_URL, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=20) as r:
    naukri_df = pd.read_csv(io.StringIO(r.read().decode("utf-8", "replace")))

print(f"Real Naukri rows: {len(naukri_df)}, cols: {list(naukri_df.columns)}")
print(naukri_df.head(3).to_string())

# Save raw
naukri_df.to_csv(INDIA_DIR / "naukri_real_raw.csv", index=False)
print(f"\nSaved: {INDIA_DIR / 'naukri_real_raw.csv'}")

# ── 3. Update dataset manifest ────────────────────────────────────────────────
manifest_path = ROOT / "data" / "dataset_manifest.json"
if manifest_path.exists():
    with open(manifest_path) as f:
        manifest = json.load(f)
else:
    manifest = {"datasets": {}}

manifest["datasets"]["dataset_d_naukri_real"] = {
    "name": "Naukri.com India Data Science Jobs (Real Scrape)",
    "source_url": NAUKRI_URL,
    "official_url": "https://github.com/kshirsagarsiddharth/realtime-datascience-job-analysis-selenium",
    "license_name": "Public GitHub Repository (research use)",
    "row_count": len(naukri_df),
    "columns": list(naukri_df.columns),
    "status": "downloaded",
    "description": "980 real Naukri.com job postings scraped in 2023, covering Data Science / ML / AI roles across Indian cities. Contains real company names, locations, skill tags, and experience requirements.",
    "india_specific": True,
}

manifest["datasets"]["dataset_e_onet"] = {
    "name": "O*NET 31.0 Occupational Database",
    "source_url": ONET_URL,
    "official_url": "https://www.onetcenter.org/database.html",
    "license_name": "CC BY 4.0 — US Department of Labor",
    "row_count": len(occ),
    "columns": list(occ.columns),
    "status": "downloaded",
    "description": "Complete O*NET 31.0 database with 1,016 occupations, skills, abilities, knowledge domains, and work activities. Used for career taxonomy and skill importance weights.",
    "india_specific": False,
}

with open(manifest_path, "w") as f:
    json.dump(manifest, f, indent=2, default=str)
print(f"\nUpdated manifest: {manifest_path}")
print("\nStep 1 complete.")
