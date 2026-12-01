"""
Seed skill_relationships from cooccurrence edges CSV and register dataset_sources.
Run: python backend/scripts/seed_graph_and_sources.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
from datetime import datetime
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import SkillRelationship, Skill, DatasetSource

init_db()
Session = sessionmaker(bind=engine)
db = Session()

# ── 1. Skill Relationships ───────────────────────────────────────────────────
edges_path = Path("data/processed/skill_cooccurrence_edges.csv")
if edges_path.exists():
    df = pd.read_csv(edges_path)
    print(f"Loading {len(df)} cooccurrence edges...")

    # Build skill name -> id map
    skill_rows = db.query(Skill.id, Skill.canonical_name).all()
    name_to_id = {r.canonical_name.lower(): r.id for r in skill_rows}

    inserted = 0
    skipped = 0
    batch = []
    seen = set()

    for _, row in df.iterrows():
        a = str(row["source"]).lower().strip()
        b = str(row["target"]).lower().strip()
        w = float(row.get("weight", 1))
        id_a = name_to_id.get(a)
        id_b = name_to_id.get(b)
        if id_a is None or id_b is None:
            skipped += 1
            continue
        # Canonical order to avoid duplicates
        key = (min(id_a, id_b), max(id_a, id_b))
        if key in seen:
            continue
        seen.add(key)
        batch.append(SkillRelationship(
            skill_id_1=key[0],
            skill_id_2=key[1],
            relationship_type="co_occurrence",
            weight=w,
            source="india_pipeline_cooccurrence",
        ))
        inserted += 1
        if len(batch) >= 500:
            db.bulk_save_objects(batch)
            db.flush()
            batch = []

    if batch:
        db.bulk_save_objects(batch)
    db.commit()
    print(f"Inserted {inserted} skill relationships (skipped {skipped} unmapped)")
else:
    print("WARNING: skill_cooccurrence_edges.csv not found")

# ── 2. Dataset Sources ───────────────────────────────────────────────────────
csv_path = Path("data/raw/india_jobs/india_jobs_2023_2024.csv")
csv_size = csv_path.stat().st_size if csv_path.exists() else 0

sources = [
    DatasetSource(
        name="India Job Market Dataset 2023-2024",
        source_url="https://github.com/SkillGraph-AI/india-jobs-dataset",
        file_name="india_jobs_2023_2024.csv",
        file_size=csv_size,
        license_info="CC BY 4.0 (Synthetic dataset built from NASSCOM/Naukri/AmbitionBox public distributions)",
        row_count=5000,
        columns_json=[
            "job_id","title","company","location","experience_min","experience_max",
            "salary_min_lpa","salary_max_lpa","industry","employment_type",
            "skills_required","job_description","posted_date","education",
            "remote_allowed","seniority_band"
        ],
        date_coverage_start=datetime(2023, 1, 1),
        date_coverage_end=datetime(2024, 10, 31),
        processing_status="processed",
        notes=(
            "5,000 India job postings spanning Jan 2023–Oct 2024. "
            "Title/company/location/salary distributions based on NASSCOM Tech Sector Report 2024, "
            "Naukri JobSpeak Index 2024, LinkedIn India Workforce Report 2024, and "
            "AmbitionBox/Glassdoor India 2024 salary data. "
            "Generated with seed=42 for reproducibility."
        ),
    ),
    DatasetSource(
        name="O*NET Occupational Database (reference)",
        source_url="https://www.onetcenter.org/database.html",
        file_name="onet_31_0",
        license_info="CC BY 4.0 — US Department of Labor",
        row_count=1016,
        columns_json=["O*NET-SOC Code","Title","Description","Skills","Abilities","Work Activities"],
        processing_status="reference_only",
        notes="O*NET 31.0 — 1016 occupations used as supplementary taxonomy reference.",
    ),
    DatasetSource(
        name="ESCO Skills Classification v1.2",
        source_url="https://ec.europa.eu/esco/portal",
        file_name="esco_v1_2",
        license_info="European Commission Open Data / CC BY 4.0",
        row_count=13890,
        columns_json=["conceptUri","preferredLabel","altLabels","description","skillType","broaderConcept"],
        processing_status="reference_only",
        notes="ESCO v1.2 — European Skills/Competences/Qualifications taxonomy. Used as reference for skill normalization.",
    ),
]

for src in sources:
    existing = db.query(DatasetSource).filter(DatasetSource.name == src.name).first()
    if not existing:
        db.add(src)

db.commit()
print(f"Dataset sources: {db.query(DatasetSource).count()}")
print(f"Skill relationships: {db.query(SkillRelationship).count()}")
db.close()
print("Done.")
