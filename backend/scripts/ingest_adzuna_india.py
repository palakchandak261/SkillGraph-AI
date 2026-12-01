"""
ingest_adzuna_india.py — Pull real India job listings from Adzuna API.

Requirements:
  - ADZUNA_APP_ID and ADZUNA_APP_KEY set in .env
  - pip install requests

Usage:
  python backend/scripts/ingest_adzuna_india.py

Respects rate limits: 25 req/min, 250/day, 1000/week.
Saves each page to data/raw/adzuna/ before DB insert (crash-safe).
Maps Adzuna fields to SkillGraph DB schema.
"""
import sys, json, time, logging, hashlib
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

try:
    import requests
except ImportError:
    print("pip install requests"); sys.exit(1)

import pandas as pd
from sqlalchemy.orm import sessionmaker
from backend.app.core.config import settings
from backend.app.db.database import engine, init_db
from backend.app.db.models import JobPosting, Skill, JobSkill, DatasetSource

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("adzuna_ingest")

APP_ID  = settings.ADZUNA_APP_ID
APP_KEY = settings.ADZUNA_APP_KEY

if not APP_ID or not APP_KEY:
    logger.error("Set ADZUNA_APP_ID and ADZUNA_APP_KEY in .env  |  Register: https://developer.adzuna.com/")
    sys.exit(1)

RAW_DIR  = Path("data/raw/adzuna")
RAW_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://api.adzuna.com/v1/api/jobs/in/search"

# India tech job searches to run
SEARCHES = [
    {"what": "Data Scientist",        "where": "Bangalore"},
    {"what": "Machine Learning",      "where": "Hyderabad"},
    {"what": "Software Engineer",     "where": "Pune"},
    {"what": "DevOps Engineer",       "where": "Mumbai"},
    {"what": "Data Engineer",         "where": "Chennai"},
    {"what": "Full Stack Developer",  "where": "Delhi"},
    {"what": "Product Manager",       "where": "Bangalore"},
    {"what": "Data Analyst",          "where": "Hyderabad"},
    {"what": "Cybersecurity Analyst", "where": "Pune"},
    {"what": "Cloud Architect",       "where": "Mumbai"},
]

RESULTS_PER_PAGE = 20
MAX_PAGES = 2  # 40 results per search = 400 total; adjust up if quota allows


def fetch_page(what: str, where: str, page: int) -> dict:
    """Fetch one page from Adzuna India endpoint."""
    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "what": what,
        "where": where,
        "results_per_page": RESULTS_PER_PAGE,
        "content-type": "application/json",
        "full_time": 1,
    }
    r = requests.get(f"{BASE_URL}/{page}", params=params, timeout=20)
    r.raise_for_status()
    return r.json()


def map_to_posting(item: dict, search_what: str) -> dict:
    """Map Adzuna result dict to JobPosting schema."""
    location = item.get("location", {})
    loc_str  = location.get("display_name", "") or ""
    # Keep only first part (city)
    loc_city = loc_str.split(",")[0].strip()[:100]

    # Adzuna salary fields
    sal_min = item.get("salary_min")
    sal_max = item.get("salary_max")

    # Adzuna salary is typically in INR for India endpoint
    return {
        "external_id": str(item.get("id", "")),
        "title": str(item.get("title", search_what))[:200],
        "company": str(item.get("company", {}).get("display_name", ""))[:200],
        "location": loc_city,
        "description": str(item.get("description", ""))[:3000],
        "salary_min": float(sal_min) if sal_min else None,
        "salary_max": float(sal_max) if sal_max else None,
        "salary_currency": "INR",
        "posted_date": item.get("created"),
        "source_name": "Adzuna India API",
        "original_url": item.get("redirect_url", ""),
    }


def main():
    init_db()
    db = sessionmaker(bind=engine)()

    # Register or update DatasetSource
    src = db.query(DatasetSource).filter(DatasetSource.name == "Adzuna India API").first()
    if not src:
        src = DatasetSource(
            name="Adzuna India API",
            source_url="https://api.adzuna.com/v1/api/jobs/in",
            license_info="Adzuna Developer API — free tier (250 req/day)",
            processing_status="ingesting",
        )
        db.add(src); db.flush()

    inserted = 0
    skipped  = 0
    all_raw  = []

    for search in SEARCHES:
        what  = search["what"]
        where = search["where"]
        logger.info(f"Fetching: '{what}' in '{where}'")

        for page in range(1, MAX_PAGES + 1):
            try:
                data = fetch_page(what, where, page)
            except requests.HTTPError as e:
                logger.warning(f"HTTP error on page {page}: {e}")
                break
            except Exception as e:
                logger.warning(f"Request error: {e}")
                break

            results = data.get("results", [])
            if not results:
                break

            # Save raw page JSON (crash-safe)
            fname = f"adzuna_{what.replace(' ','_')}_{where}_p{page}.json"
            with open(RAW_DIR / fname, "w") as f:
                json.dump(results, f)

            for item in results:
                mapped = map_to_posting(item, what)
                ext_id = mapped["external_id"]

                # Skip duplicates
                if ext_id and db.query(JobPosting).filter(JobPosting.external_id == ext_id).first():
                    skipped += 1
                    continue

                posted = None
                if mapped["posted_date"]:
                    try: posted = datetime.fromisoformat(str(mapped["posted_date"])[:19])
                    except: pass

                jp = JobPosting(
                    external_id=ext_id,
                    source_id=src.id,
                    title=mapped["title"],
                    normalized_title=mapped["title"],
                    company=mapped["company"],
                    location=mapped["location"],
                    normalized_location=mapped["location"],
                    description=mapped["description"],
                    salary_min=mapped["salary_min"],
                    salary_max=mapped["salary_max"],
                    salary_currency="INR",
                    posted_date=posted,
                    is_active=True,
                )
                db.add(jp)
                all_raw.append(mapped)
                inserted += 1

            db.flush()
            logger.info(f"  Page {page}: +{len(results)} results (total inserted so far: {inserted})")
            time.sleep(2.5)  # 25 req/min = 1 per 2.4s; stay safe

    db.commit()

    # Update source metadata
    src.row_count = inserted
    src.processing_status = "processed"
    db.commit()

    logger.info(f"Adzuna ingest complete: inserted={inserted}, skipped={skipped}")

    # Save combined CSV
    if all_raw:
        df = pd.DataFrame(all_raw)
        out = RAW_DIR / f"adzuna_india_jobs_{datetime.now().strftime('%Y%m%d')}.csv"
        df.to_csv(out, index=False)
        logger.info(f"Saved CSV: {out} ({len(df)} rows)")

    db.close()
    print(f"\nDone. {inserted} new Adzuna India jobs added to DB.")
    print(f"Now re-run: python backend/scripts/upgrade_pipeline.py")
    print(f"to process descriptions, extract skills, and update forecasts.")


if __name__ == "__main__":
    main()
