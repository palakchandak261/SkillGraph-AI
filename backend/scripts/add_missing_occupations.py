"""Add missing India-specific occupations and link their skills."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import func
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import Occupation, Skill, OccupationSkill, JobPosting, JobSkill

init_db()
db = sessionmaker(bind=engine)()

MISSING = {
    "ML Engineer": "Applies machine learning techniques to design, build, and deploy ML systems at scale in production environments.",
    "AI/ML Research Scientist": "Conducts research on ML algorithms and translates findings into practical AI applications.",
    "DevOps Engineer": "Automates infrastructure, CI/CD pipelines, and deployment processes to enable continuous delivery.",
    "Embedded Systems Engineer": "Programs microcontrollers and embedded processors for hardware products using C, C++, and RTOS.",
}

skill_map = {sk.canonical_name.lower(): sk.id for sk in db.query(Skill).all()}
inserted_occs = 0
inserted_skills = 0

for title, desc in MISSING.items():
    existing = db.query(Occupation).filter(Occupation.title == title).first()
    if existing:
        occ = existing
    else:
        occ = Occupation(title=title, description=desc, taxonomy_source="india_pipeline", aliases_json=[])
        db.add(occ)
        db.flush()
        inserted_occs += 1

    # Link skills from job postings
    jobs = db.query(JobPosting).filter(JobPosting.title == title).all()
    jp_ids = [j.id for j in jobs]
    total = max(1, len(jp_ids))

    skill_counts = (
        db.query(Skill.id, Skill.canonical_name, func.count(JobSkill.id).label("c"))
        .join(JobSkill, Skill.id == JobSkill.skill_id)
        .filter(JobSkill.job_id.in_(jp_ids))
        .group_by(Skill.id).all()
    ) if jp_ids else []

    seen = {(r.occupation_id, r.skill_id) for r in db.query(OccupationSkill).filter(OccupationSkill.occupation_id == occ.id).all()}
    for sk_id, sk_name, cnt in skill_counts:
        if (occ.id, sk_id) in seen: continue
        db.add(OccupationSkill(
            occupation_id=occ.id, skill_id=sk_id,
            importance_score=round(min(1.0, cnt/total), 4),
            taxonomy_source="india_pipeline",
            relationship_type="empirical_demand",
        ))
        inserted_skills += 1

db.commit()
print(f"Added {inserted_occs} occupations, {inserted_skills} occupation-skills")
print(f"Total occupations: {db.query(Occupation).count()}")
print(f"Total occupation_skills: {db.query(OccupationSkill).count()}")
db.close()
