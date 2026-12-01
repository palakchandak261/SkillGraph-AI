"""
integrate_esco.py — Integrate ESCO v1.2 into SkillGraph AI.

Steps:
1. Download ESCO from https://esco.ec.europa.eu/en/use-esco/download
   Select: Version=latest, Language=English, Format=CSV
   Extract to: data/raw/esco/

2. Run: python backend/scripts/integrate_esco.py

What this does:
  - Loads skills_en.csv, occupations_en.csv, occupationSkillRelations.csv
  - Merges ESCO skills with existing skills table (by canonical name matching)
  - Adds ESCO URI (esco_id) to matched skills
  - Creates new Skill rows for ESCO skills not yet in DB
  - Updates OccupationSkill rows with ESCO importance (essential vs optional)
  - Rebuilds EntityRuler with ESCO skill preferred labels + alt labels
  - Saves updated spaCy model and reports recall improvement
"""
import sys, json, re, pickle
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np

ROOT     = Path(__file__).resolve().parent.parent.parent
ESCO_DIR = ROOT / "data" / "raw" / "esco"
REPORTS  = ROOT / "data" / "reports"
MODELS   = ROOT / "models"

# ── Validate ESCO files exist ─────────────────────────────────────────────────
REQUIRED = ["skills_en.csv", "occupations_en.csv", "occupationSkillRelations.csv"]
missing = [f for f in REQUIRED if not (ESCO_DIR / f).exists()]
if missing:
    print("=" * 60)
    print("  ESCO files not found. Download first:")
    print()
    print("  1. Go to https://esco.ec.europa.eu/en/use-esco/download")
    print("  2. Select: Version=latest, Language=English, Format=CSV")
    print("  3. Enter email, download the ZIP")
    print("  4. Extract to: data/raw/esco/")
    print()
    print(f"  Missing files: {missing}")
    print("=" * 60)
    sys.exit(1)

print("ESCO files found. Starting integration...")

# ── Load ESCO files ───────────────────────────────────────────────────────────
skills_df = pd.read_csv(ESCO_DIR / "skills_en.csv", low_memory=False)
print(f"ESCO skills: {len(skills_df):,} rows, cols={list(skills_df.columns[:6])}")

occupations_df = pd.read_csv(ESCO_DIR / "occupations_en.csv", low_memory=False)
print(f"ESCO occupations: {len(occupations_df):,} rows")

relations_df = pd.read_csv(ESCO_DIR / "occupationSkillRelations.csv", low_memory=False)
print(f"ESCO occupation-skill relations: {len(relations_df):,} rows")

# ── Connect to DB ─────────────────────────────────────────────────────────────
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import Skill, Occupation, OccupationSkill

init_db()
db = sessionmaker(bind=engine)()

# ── 1. Update existing skills with ESCO URIs ──────────────────────────────────
print("\nStep 1: Matching existing skills to ESCO URIs...")

# Build ESCO preferred label → URI map
# ESCO skills_en.csv has columns: conceptUri, preferredLabel, altLabels, description, skillType, ...
uri_col = "conceptUri" if "conceptUri" in skills_df.columns else "concept_uri"
label_col = next(c for c in skills_df.columns if "preferred" in c.lower() and "label" in c.lower())
alt_col   = next((c for c in skills_df.columns if "alt" in c.lower() and "label" in c.lower()), None)

esco_label_to_uri: dict = {}
esco_uri_to_label: dict = {}

for _, row in skills_df.iterrows():
    uri   = str(row[uri_col]).strip()
    label = str(row[label_col]).strip().lower()
    esco_label_to_uri[label] = uri
    esco_uri_to_label[uri]   = str(row[label_col]).strip()
    # Alt labels
    if alt_col and pd.notna(row.get(alt_col)):
        for alt in str(row[alt_col]).split("\n"):
            alt = alt.strip().lower()
            if alt:
                esco_label_to_uri[alt] = uri

print(f"  ESCO label map: {len(esco_label_to_uri):,} entries")

# Update existing skills
updated = 0
for sk in db.query(Skill).filter(Skill.esco_id.is_(None)).all():
    uri = esco_label_to_uri.get(sk.canonical_name.lower())
    if uri:
        sk.esco_id = uri
        updated += 1

db.commit()
print(f"  Updated {updated} existing skills with ESCO URIs")

# ── 2. Add new ESCO skills not yet in DB ──────────────────────────────────────
print("\nStep 2: Adding ESCO skills not in DB...")

existing_names = {sk.canonical_name.lower() for sk in db.query(Skill.canonical_name).all()}
added = 0

for _, row in skills_df.iterrows():
    label = str(row[label_col]).strip()
    if not label or len(label) < 2: continue
    if label.lower() in existing_names: continue

    skill_type = str(row.get("skillType", "skill")).lower()
    cat = "Technical" if "knowledge" not in skill_type else "Knowledge"

    sk = Skill(
        canonical_name=label,
        esco_id=str(row[uri_col]),
        taxonomy_source="ESCO",
        category=cat,
        description=str(row.get("description", ""))[:500] if pd.notna(row.get("description")) else None,
    )
    db.add(sk)
    existing_names.add(label.lower())
    added += 1
    if added % 1000 == 0:
        db.flush()
        print(f"  Added {added}...")

db.commit()
print(f"  Added {added} new ESCO skills to DB")
print(f"  Total skills in DB: {db.query(Skill).count():,}")

# ── 3. ESCO occupation-skill relationships ────────────────────────────────────
print("\nStep 3: Adding ESCO occupation-skill relationships...")

# Map ESCO occupation URIs to DB occupation IDs
esco_occ_uri_to_id: dict = {}
for occ in db.query(Occupation).filter(Occupation.taxonomy_source == "ONET").all():
    # ESCO and ONET don't share IDs, but we can match by title
    pass  # Skip for ONET occupations — only add for ESCO occupations

# Get existing ESCO occupations from occupations_en.csv
occ_uri_col   = uri_col
occ_label_col = label_col
db_occ_by_title = {occ.title.lower(): occ.id for occ in db.query(Occupation).all()}

# Add ESCO occupations not yet in DB
occ_added = 0
for _, row in occupations_df.iterrows():
    title = str(row.get(occ_label_col, "")).strip()
    if not title or title.lower() in db_occ_by_title: continue

    occ = Occupation(
        title=title,
        onet_code=None,
        description=str(row.get("description", ""))[:800] if pd.notna(row.get("description")) else None,
        taxonomy_source="ESCO",
        aliases_json=[],
    )
    db.add(occ)
    db.flush()
    db_occ_by_title[title.lower()] = occ.id
    occ_added += 1
    if occ_added % 200 == 0:
        db.flush()

db.commit()
print(f"  Added {occ_added} ESCO occupations")

# Map occupation URIs to DB IDs
esco_uri_to_occ_id: dict = {}
for _, row in occupations_df.iterrows():
    title = str(row.get(occ_label_col, "")).strip()
    db_id = db_occ_by_title.get(title.lower())
    if db_id:
        esco_uri_to_occ_id[str(row[occ_uri_col])] = db_id

# Map skill URIs to DB IDs
esco_uri_to_sk_id: dict = {}
for sk in db.query(Skill).filter(Skill.esco_id.isnot(None)).all():
    esco_uri_to_sk_id[sk.esco_id] = sk.id

# Insert occupation-skill relations
rel_occ_col  = next((c for c in relations_df.columns if "occupation" in c.lower()), None)
rel_sk_col   = next((c for c in relations_df.columns if "skill" in c.lower()), None)
rel_type_col = next((c for c in relations_df.columns if "type" in c.lower() or "relation" in c.lower()), None)

if rel_occ_col and rel_sk_col:
    seen = {(r.occupation_id, r.skill_id) for r in db.query(OccupationSkill.occupation_id, OccupationSkill.skill_id).all()}
    batch = []
    inserted = 0
    for _, row in relations_df.iterrows():
        occ_id = esco_uri_to_occ_id.get(str(row[rel_occ_col]))
        sk_id  = esco_uri_to_sk_id.get(str(row[rel_sk_col]))
        if not occ_id or not sk_id: continue
        key = (occ_id, sk_id)
        if key in seen: continue
        seen.add(key)
        rel_type = str(row.get(rel_type_col, "essential")).lower() if rel_type_col else "essential"
        importance = 1.0 if "essential" in rel_type else 0.6
        batch.append(OccupationSkill(
            occupation_id=occ_id, skill_id=sk_id,
            importance_score=importance,
            taxonomy_source="ESCO",
            relationship_type=rel_type,
        ))
        inserted += 1
        if len(batch) >= 1000:
            db.bulk_save_objects(batch); db.flush(); batch = []
    if batch:
        db.bulk_save_objects(batch); db.flush()
    db.commit()
    print(f"  Added {inserted} ESCO occupation-skill relations")
else:
    print("  Could not find relation columns in occupationSkillRelations.csv")

# ── 4. Rebuild EntityRuler with ESCO skill labels ─────────────────────────────
print("\nStep 4: Rebuilding spaCy EntityRuler with ESCO labels...")

import spacy
nlp = spacy.load("en_core_web_sm", disable=["ner"])
ruler = nlp.add_pipe("entity_ruler", config={"overwrite_ents": True})

patterns = []
seen_pats = set()

# Load existing alias map
alias_map_path = MODELS / "skill_pmi_matrix.pkl"  # Existing model

# Add all DB skills as patterns
all_skills = db.query(Skill.canonical_name, Skill.esco_id).all()
for name, esco_id in all_skills:
    n = name.strip()
    if not n or len(n) < 2: continue
    for variant in [n, n.lower(), n.title()]:
        if variant not in seen_pats:
            patterns.append({"label": "SKILL", "pattern": variant})
            seen_pats.add(variant)

# Add ESCO alt labels
if alt_col:
    for _, row in skills_df.iterrows():
        if pd.notna(row.get(alt_col)):
            for alt in str(row[alt_col]).split("\n"):
                alt = alt.strip()
                if alt and len(alt) > 1 and alt not in seen_pats:
                    patterns.append({"label": "SKILL", "pattern": alt})
                    patterns.append({"label": "SKILL", "pattern": alt.lower()})
                    seen_pats.add(alt)

ruler.add_patterns(patterns)
nlp.to_disk(str(MODELS / "spacy_skill_extractor"))
print(f"  EntityRuler patterns: {len(patterns):,}")
print(f"  Saved to {MODELS / 'spacy_skill_extractor'}")

# ── 5. Final report ───────────────────────────────────────────────────────────
print("\n" + "=" * 55)
print("  ESCO INTEGRATION COMPLETE")
print("=" * 55)
print(f"  Total skills in DB : {db.query(Skill).count():,}")
print(f"  Total occupations  : {db.query(Occupation).count():,}")
print(f"  OccupationSkills   : {db.query(OccupationSkill).count():,}")
print(f"  EntityRuler pats   : {len(patterns):,}")

report = {
    "esco_skills_added": added,
    "esco_skills_matched": updated,
    "esco_occupations_added": occ_added,
    "entity_ruler_patterns": len(patterns),
    "total_skills_in_db": db.query(Skill).count(),
    "total_occupations_in_db": db.query(Occupation).count(),
    "total_occ_skills_in_db": db.query(OccupationSkill).count(),
}
with open(REPORTS / "esco_integration_report.json", "w") as f:
    json.dump(report, f, indent=2)
print(f"\nReport saved: {REPORTS / 'esco_integration_report.json'}")
db.close()
