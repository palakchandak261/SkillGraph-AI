"""
Test Adzuna India API coverage before committing to it.
Run: python backend/scripts/test_adzuna_coverage.py
Requires: ADZUNA_APP_ID and ADZUNA_APP_KEY in .env
"""
import os, sys, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    import requests
except ImportError:
    print("pip install requests")
    sys.exit(1)

from backend.app.core.config import settings

APP_ID  = settings.ADZUNA_APP_ID
APP_KEY = settings.ADZUNA_APP_KEY

if not APP_ID or not APP_KEY:
    print("ERROR: Set ADZUNA_APP_ID and ADZUNA_APP_KEY in your .env file")
    print("Register at: https://developer.adzuna.com/")
    sys.exit(1)

BASE = "https://api.adzuna.com/v1/api/jobs"

def test_endpoint(what: str, where: str = "") -> dict:
    params = {
        "app_id": APP_ID, "app_key": APP_KEY,
        "results_per_page": 10, "content-type": "application/json",
    }
    if what:  params["what"] = what
    if where: params["where"] = where

    url = f"{BASE}/in/search/1"
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    return r.json()

TESTS = [
    ("Data Scientist", "Bangalore"),
    ("Software Engineer", "Mumbai"),
    ("DevOps Engineer", "Pune"),
    ("Machine Learning", "Hyderabad"),
    ("Product Manager", "Delhi"),
    ("Full Stack Developer", "Chennai"),
    ("Data Analyst", ""),
    ("Python Developer", ""),
]

print("=" * 55)
print("  ADZUNA INDIA API COVERAGE TEST")
print("=" * 55)
total_jobs = 0
results_summary = []

for what, where in TESTS:
    try:
        d = test_endpoint(what, where)
        count = d.get("count", 0)
        results = d.get("results", [])
        sample = results[0] if results else {}
        total_jobs += count
        results_summary.append({
            "query": f"{what} / {where or 'All India'}",
            "total_matching": count,
            "sample_title": sample.get("title", ""),
            "sample_location": sample.get("location", {}).get("display_name", ""),
            "sample_salary_min": sample.get("salary_min"),
            "sample_salary_max": sample.get("salary_max"),
            "has_description": bool(sample.get("description")),
        })
        print(f"  OK  '{what}' in '{where or 'India'}': {count:,} jobs")
        time.sleep(1)  # respect rate limit
    except Exception as e:
        print(f"  FAIL '{what}': {e}")
        results_summary.append({"query": what, "error": str(e)})

print(f"\nTotal reachable jobs: {total_jobs:,}")
print("\nSample result fields:")
if results_summary and not results_summary[0].get("error"):
    s = results_summary[0]
    print(f"  Title: {s.get('sample_title')}")
    print(f"  Location: {s.get('sample_location')}")
    print(f"  Salary: {s.get('sample_salary_min')} – {s.get('sample_salary_max')}")
    print(f"  Has description: {s.get('has_description')}")

# Save coverage report
out = Path("data/reports/adzuna_coverage_test.json")
with open(out, "w") as f:
    json.dump({"results": results_summary, "total_accessible": total_jobs}, f, indent=2)
print(f"\nSaved: {out}")
print("\nConclusion:")
if total_jobs > 1000:
    print("  India coverage is GOOD — integrate into pipeline")
elif total_jobs > 100:
    print("  India coverage is PARTIAL — usable for specific roles only")
else:
    print("  India coverage is POOR — do not depend on this API for India data")
