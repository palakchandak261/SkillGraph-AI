"""
Fix occupation_skills to also include India tech skills (from job extractions).
Maps each ONET occupation to real India skills extracted from matching job postings.
Run: python backend/scripts/fix_occ_skills_mapping.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import Occupation, Skill, OccupationSkill, JobPosting, JobSkill

init_db()
Session = sessionmaker(bind=engine)
db = Session()

# India title -> ONET occupation title mapping
INDIA_TO_ONET = {
    "Data Scientist": "Data Scientists",
    "ML Engineer": "Machine Learning Engineers",
    "AI/ML Research Scientist": "Machine Learning Engineers",
    "Software Engineer": "Software Developers",
    "Backend Developer": "Software Developers",
    "Full Stack Developer": "Web Developers",
    "Frontend Developer": "Web Developers",
    "DevOps Engineer": "DevOps Engineers",
    "Cloud Architect": "Computer and Information Systems Managers",
    "Data Engineer": "Database Architects",
    "Data Analyst": "Database Administrators and Architects",
    "QA Engineer": "Software Quality Assurance Analysts and Testers",
    "Automation Test Engineer": "Software Quality Assurance Analysts and Testers",
    "Product Manager": "Computer and Information Systems Managers",
    "Business Analyst": "Management Analysts",
    "Android Developer": "Software Developers",
    "iOS Developer": "Software Developers",
    "Cybersecurity Analyst": "Information Security Analysts",
    "Site Reliability Engineer": "Computer Systems Analysts",
    "Platform Engineer": "Software Developers",
    "Solution Architect": "Computer Network Architects",
    "Technical Lead": "Software Developers",
    "Scrum Master": "Project Management Specialists",
    "Database Administrator": "Database Administrators and Architects",
    "Network Engineer": "Network and Computer Systems Administrators",
    "Embedded Systems Engineer": "Electrical and Electronics Engineers",
    "UI/UX Designer": "Web and Digital Interface Designers",
    "Salesforce Developer": "Software Developers",
    "SAP Consultant": "Computer Systems Analysts",
    "RPA Developer": "Software Developers",
    "Blockchain Developer": "Software Developers",
    "System Administrator": "Network and Computer Systems Administrators",
    "ETL Developer": "Database Architects",
}

# Build lookup
onet_title_to_id = {}
for occ in db.query(Occupation.id, Occupation.title).all():
    onet_title_to_id[occ.title.lower()] = occ.id

skill_name_to_id = {}
for sk in db.query(Skill.id, Skill.canonical_name).all():
    skill_name_to_id[sk.canonical_name.lower()] = sk.id

print(f"Occupations in DB: {len(onet_title_to_id)}")
print(f"Skills in DB: {len(skill_name_to_id)}")

# For each India title, find matching ONET occupation
# and add India skills from job postings as OccupationSkills
inserted = 0
skipped = 0
seen = set()

# First collect existing occupation_skill keys to avoid duplicates
existing = set()
for row in db.query(OccupationSkill.occupation_id, OccupationSkill.skill_id).all():
    existing.add((row.occupation_id, row.skill_id))
print(f"Existing occupation_skills: {len(existing)}")

for india_title, onet_title in INDIA_TO_ONET.items():
    occ_id = onet_title_to_id.get(onet_title.lower())
    if not occ_id:
        # Try partial match
        for t, oid in onet_title_to_id.items():
            if onet_title.lower() in t or t in onet_title.lower():
                occ_id = oid
                break
    if not occ_id:
        print(f"  SKIP (no ONET match): {india_title} -> {onet_title}")
        skipped += 1
        continue

    # Find job postings for this India title
    jobs = db.query(JobPosting).filter(JobPosting.title == india_title).all()
    if not jobs:
        continue
    jp_ids = [j.id for j in jobs]
    total_jobs = len(jp_ids)

    # Count skill frequency across these jobs
    skill_counts = (
        db.query(Skill.id, Skill.canonical_name, func.count(JobSkill.id).label("cnt"))
        .join(JobSkill, Skill.id == JobSkill.skill_id)
        .filter(JobSkill.job_id.in_(jp_ids))
        .group_by(Skill.id, Skill.canonical_name)
        .order_by(func.count(JobSkill.id).desc())
        .all()
    )

    batch = []
    for sk_id, sk_name, cnt in skill_counts:
        importance = round(min(1.0, cnt / total_jobs), 4)
        key = (occ_id, sk_id)
        if key in existing:
            continue
        existing.add(key)
        batch.append(OccupationSkill(
            occupation_id=occ_id,
            skill_id=sk_id,
            importance_score=importance,
            taxonomy_source="india_pipeline",
            relationship_type="empirical_demand",
        ))
        inserted += 1

    if batch:
        db.bulk_save_objects(batch)
        db.flush()

db.commit()
print(f"\nInserted {inserted} new occupation_skills (India tech skills)")
print(f"Total occupation_skills: {db.query(OccupationSkill).count()}")

# Verify Data Scientists occupation now has Python
ds_occ = db.query(Occupation).filter(Occupation.title == "Data Scientists").first()
if ds_occ:
    py_sk = db.query(Skill).filter(Skill.canonical_name == "python").first()
    if py_sk:
        link = db.query(OccupationSkill).filter(
            OccupationSkill.occupation_id == ds_occ.id,
            OccupationSkill.skill_id == py_sk.id
        ).first()
        print(f"\nData Scientists + python: {link is not None} (importance={link.importance_score if link else 'N/A'})")

db.close()
print("Done.")
