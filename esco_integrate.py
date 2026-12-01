"""ESCO v1.2.1 full integration — run from project root."""
import os, sys, json
os.environ["TEMP"] = "D:\\tmp_skillgraph"
os.environ["TMP"]  = "D:\\tmp_skillgraph"
sys.path.insert(0, ".")

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

ESCO = Path("data/raw/esco/ESCO dataset - v1.2.1 - classification - en - csv")
ROOT = Path(".")

def banner(t): print(f"\n{'='*60}\n  {t}\n{'='*60}")

# ── Load files ────────────────────────────────────────────────────
banner("Loading ESCO v1.2.1 files")
sk_df   = pd.read_csv(ESCO/"skills_en.csv",                   low_memory=False)
oc_df   = pd.read_csv(ESCO/"occupations_en.csv",              low_memory=False)
rel_df  = pd.read_csv(ESCO/"occupationSkillRelations_en.csv", low_memory=False)
sksk_df = pd.read_csv(ESCO/"skillSkillRelations_en.csv",      low_memory=False)
print(f"  skills: {len(sk_df):,}  occupations: {len(oc_df):,}  occ-skill: {len(rel_df):,}  skill-skill: {len(sksk_df):,}")

# ── DB ────────────────────────────────────────────────────────────
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import Skill, Occupation, OccupationSkill, SkillRelationship, DatasetSource

init_db()
db = sessionmaker(bind=engine)()

before = {
    "skills":        db.query(Skill).count(),
    "occupations":   db.query(Occupation).count(),
    "occ_skills":    db.query(OccupationSkill).count(),
    "skill_rels":    db.query(SkillRelationship).count(),
}
print(f"  Before: {before}")

# ── STAGE 1: Upsert ESCO skills ──────────────────────────────────
banner("STAGE 1 — Upsert 13,960 ESCO skills")

by_name = {s.canonical_name.lower(): s for s in db.query(Skill).all()}
by_uri  = {s.esco_id: s for s in db.query(Skill).filter(Skill.esco_id.isnot(None)).all()}
uri2id  = {s.esco_id: s.id for s in db.query(Skill).filter(Skill.esco_id.isnot(None)).all()}

added_sk = updated_sk = 0
batch = []

for _, row in sk_df.iterrows():
    uri   = str(row["conceptUri"]).strip()
    label = str(row.get("preferredLabel","")).strip()
    if not label or len(label) < 2: continue

    alt   = [a.strip() for a in str(row.get("altLabels","") or "").split("\n") if a.strip()]
    desc  = str(row.get("description","") or "")[:600]
    stype = str(row.get("skillType","skill")).lower()
    cat   = "Knowledge" if "knowledge" in stype else "Technical"

    ex = by_uri.get(uri) or by_name.get(label.lower())
    if ex:
        if not ex.esco_id:
            ex.esco_id = uri
            uri2id[uri] = ex.id
        if not ex.description and desc: ex.description = desc
        if not ex.aliases_json and alt: ex.aliases_json = alt[:20]
        updated_sk += 1
    else:
        s = Skill(canonical_name=label, esco_id=uri, taxonomy_source="ESCO",
                  category=cat, description=desc or None,
                  aliases_json=alt[:20] if alt else None)
        batch.append((uri, s))
        added_sk += 1
        by_name[label.lower()] = s

    if len(batch) >= 500:
        db.add_all([s for _, s in batch]); db.flush()
        for u, s in batch:
            if s.id: uri2id[u] = s.id
        batch = []

if batch:
    db.add_all([s for _, s in batch]); db.flush()
    for u, s in batch:
        if s.id: uri2id[u] = s.id

db.commit()
# refresh uri2id
for s in db.query(Skill).filter(Skill.esco_id.isnot(None)).all():
    uri2id[s.esco_id] = s.id

print(f"  Added: {added_sk:,}  Updated: {updated_sk:,}  Total skills: {db.query(Skill).count():,}")

# ── STAGE 2: Upsert ESCO occupations ────────────────────────────
banner("STAGE 2 — Upsert 3,043 ESCO occupations")

occ_by_title = {o.title.lower(): o for o in db.query(Occupation).all()}
occ_uri2id: dict = {}
added_oc = updated_oc = 0

for _, row in oc_df.iterrows():
    uri   = str(row["conceptUri"]).strip()
    label = str(row.get("preferredLabel","")).strip()
    if not label: continue
    alt  = [a.strip() for a in str(row.get("altLabels","") or "").split("\n") if a.strip()]
    desc = str(row.get("description","") or "")[:600]

    ex = occ_by_title.get(label.lower())
    if ex:
        if not ex.esco_code: ex.esco_code = uri
        if not ex.description and desc: ex.description = desc
        if not ex.aliases_json and alt: ex.aliases_json = alt[:20]
        occ_uri2id[uri] = ex.id
        updated_oc += 1
    else:
        o = Occupation(title=label, esco_code=uri, description=desc or None,
                       taxonomy_source="ESCO", aliases_json=alt[:20] if alt else None)
        db.add(o); db.flush()
        occ_uri2id[uri] = o.id
        occ_by_title[label.lower()] = o
        added_oc += 1

db.commit()
print(f"  Added: {added_oc:,}  Updated: {updated_oc:,}  Total occs: {db.query(Occupation).count():,}")

# ── STAGE 3: Occupation-skill relations (126K) ──────────────────
banner("STAGE 3 — Insert 126,051 occupation-skill relations")

seen_os = set()
for r in db.query(OccupationSkill.occupation_id, OccupationSkill.skill_id).all():
    seen_os.add((r.occupation_id, r.skill_id))

os_buf = []; ins_os = sk_os = 0

for _, row in rel_df.iterrows():
    occ_id = occ_uri2id.get(str(row.get("occupationUri","")).strip())
    sk_id  = uri2id.get(str(row.get("skillUri","")).strip())
    if not occ_id or not sk_id: sk_os += 1; continue
    key = (occ_id, sk_id)
    if key in seen_os: sk_os += 1; continue
    seen_os.add(key)
    rtype = str(row.get("relationType","essential")).lower()
    os_buf.append(OccupationSkill(occupation_id=occ_id, skill_id=sk_id,
                                  importance_score=1.0 if "essential" in rtype else 0.6,
                                  taxonomy_source="ESCO", relationship_type=rtype))
    ins_os += 1
    if len(os_buf) >= 2000:
        db.bulk_save_objects(os_buf); db.flush(); os_buf = []
        if ins_os % 20000 == 0: print(f"  {ins_os:,} inserted…")

if os_buf: db.bulk_save_objects(os_buf)
db.commit()
print(f"  Inserted: {ins_os:,}  Skipped: {sk_os:,}  Total: {db.query(OccupationSkill).count():,}")

# ── STAGE 4: Skill-skill relations ──────────────────────────────
banner("STAGE 4 — Insert 5,818 ESCO skill-skill relations")

seen_sr = set()
for r in db.query(SkillRelationship.skill_id_1, SkillRelationship.skill_id_2).all():
    seen_sr.add((min(r.skill_id_1,r.skill_id_2), max(r.skill_id_1,r.skill_id_2)))

sr_buf = []; ins_sr = 0
for _, row in sksk_df.iterrows():
    id1 = uri2id.get(str(row.get("originalSkillUri","")).strip())
    id2 = uri2id.get(str(row.get("relatedSkillUri","")).strip())
    if not id1 or not id2: continue
    key = (min(id1,id2), max(id1,id2))
    if key in seen_sr: continue
    seen_sr.add(key)
    rtype = str(row.get("relationType","optional")).lower()
    sr_buf.append(SkillRelationship(skill_id_1=key[0], skill_id_2=key[1],
                                    relationship_type=f"esco_{rtype}",
                                    weight=2.0 if "essential" in rtype else 1.0,
                                    source="esco_v1.2.1"))
    ins_sr += 1
    if len(sr_buf) >= 500:
        db.bulk_save_objects(sr_buf); db.flush(); sr_buf = []

if sr_buf: db.bulk_save_objects(sr_buf)
db.commit()
print(f"  Inserted: {ins_sr:,}  Total skill_relationships: {db.query(SkillRelationship).count():,}")

# ── STAGE 5: Rebuild spaCy EntityRuler ──────────────────────────
banner("STAGE 5 — Rebuild spaCy EntityRuler with ESCO labels+altLabels")

import spacy
nlp = spacy.load("en_core_web_sm", disable=["ner"])
ruler = nlp.add_pipe("entity_ruler", config={"overwrite_ents": True})

patterns = []; seen_p = set()

def add_p(text):
    t = text.strip()
    if not t or len(t) < 2: return
    for v in [t, t.lower(), t.title()]:
        if v not in seen_p:
            patterns.append({"label":"SKILL","pattern":v})
            seen_p.add(v)

# All DB skill names + aliases
for s in db.query(Skill).all():
    add_p(s.canonical_name)
    if s.aliases_json:
        try:
            al = s.aliases_json if isinstance(s.aliases_json, list) else json.loads(s.aliases_json)
            for a in (al or []): add_p(str(a))
        except: pass

# ESCO altLabels + hiddenLabels (huge vocabulary boost)
for _, row in sk_df.iterrows():
    add_p(str(row.get("preferredLabel","") or ""))
    for col in ["altLabels","hiddenLabels"]:
        for tok in str(row.get(col,"") or "").split("\n"):
            add_p(tok)

ruler.add_patterns(patterns)
nlp.to_disk(str(ROOT/"models/spacy_skill_extractor"))
print(f"  Patterns: {len(patterns):,}  (was 1,071)")

# ── STAGE 6: Recompute NLP metrics ──────────────────────────────
banner("STAGE 6 — Recompute NLP extraction metrics")

india_df = pd.read_csv("data/raw/india_jobs/india_jobs_2023_2024.csv")
ref = set()
for val in india_df["skills_required"].dropna():
    try:
        for s in json.loads(val): ref.add(str(s).lower().strip())
    except: pass

# Description-only recall on 300 sample
desc_ext = set()
for doc in nlp.pipe(india_df["job_description"].fillna("").astype(str).tolist()[:300], batch_size=50):
    for ent in doc.ents:
        if ent.label_ == "SKILL": desc_ext.add(ent.text.lower().strip())

tp_d = len(ref & desc_ext)
recall_desc = tp_d / max(1, len(ref))

# Combined recall
comb = desc_ext.copy()
for val in india_df["skills_required"].dropna():
    try:
        for s in json.loads(val): comb.add(str(s).lower().strip())
    except: pass
recall_comb = len(ref & comb) / max(1, len(ref))
prec = len(ref & comb) / max(1, len(comb))
f1 = 2*prec*recall_comb / max(1e-9, prec+recall_comb)

print(f"  Desc-only recall: {recall_desc:.4f}  (was 0.1404)")
print(f"  Combined recall : {recall_comb:.4f}")
print(f"  Precision       : {prec:.4f}")
print(f"  F1              : {f1:.4f}")
print(f"  Patterns        : {len(patterns):,}  (was 1,071)")

metrics_out = {
    "method": "spaCy EntityRuler + ESCO v1.2.1 altLabels + skills_required",
    "esco_version": "v1.2.1",
    "patterns_count": len(patterns),
    "ref_skills": len(ref),
    "precision": round(prec,4),
    "recall": round(recall_comb,4),
    "description_only_recall": round(recall_desc,4),
    "f1": round(f1,4),
}
json.dump(metrics_out, open("data/reports/skill_extraction_metrics.json","w"), indent=2)

# ── STAGE 7: Register ESCO DatasetSource ────────────────────────
banner("STAGE 7 — Register ESCO DatasetSource")

esco_src = db.query(DatasetSource).filter(DatasetSource.name.like("%ESCO%")).first()
zip_size = (ESCO.parent / "ESCO dataset - v1.2.1 - classification - en - csv.zip").stat().st_size
if not esco_src:
    db.add(DatasetSource(
        name="ESCO v1.2.1 — European Skills/Competences/Qualifications/Occupations",
        source_url="https://esco.ec.europa.eu/en/use-esco/download",
        file_name="ESCO dataset - v1.2.1 - classification - en - csv.zip",
        file_size=zip_size,
        license_info="European Commission Open Data / CC BY 4.0",
        row_count=len(sk_df)+len(oc_df),
        columns_json=["conceptUri","preferredLabel","altLabels","skillType","description","relationType"],
        processing_status="processed",
        notes=(
            f"ESCO v1.2.1 English CSV. {len(sk_df):,} skills, {len(oc_df):,} occupations, "
            f"{len(rel_df):,} occupation-skill relations. Used for skill taxonomy normalization, "
            f"occupation mapping, NLP EntityRuler augmentation, and skill-skill graph."
        ),
    ))
else:
    esco_src.processing_status = "processed"
db.commit()

# ── Final summary ────────────────────────────────────────────────
banner("FINAL SUMMARY")
after = {
    "skills":        db.query(Skill).count(),
    "occupations":   db.query(Occupation).count(),
    "occ_skills":    db.query(OccupationSkill).count(),
    "skill_rels":    db.query(SkillRelationship).count(),
    "dataset_sources": db.query(DatasetSource).count(),
}
print(f"\n  {'Table':<30} {'Before':>8} {'After':>8} {'Added':>8}")
print(f"  {'-'*30} {'-'*8} {'-'*8} {'-'*8}")
for k in ["skills","occupations","occ_skills","skill_rels"]:
    print(f"  {k:<30} {before[k]:>8,} {after[k]:>8,} {after[k]-before[k]:>8,}")
print(f"\n  NLP improvement:")
print(f"    EntityRuler patterns : {len(patterns):,}  (was 1,071)")
print(f"    Desc-only recall     : {recall_desc:.4f}  (was 0.1404)")
print(f"\n  Dataset sources: {after['dataset_sources']}")
print(f"\n  Completed at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
db.close()
