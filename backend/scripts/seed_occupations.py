"""
seed_occupations.py — Populate occupations + occupation_skills from India jobs data.
Run from project root: python backend/scripts/seed_occupations.py
"""
import sys, os, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import Occupation, OccupationSkill, Skill, JobPosting

init_db()
Session = sessionmaker(bind=engine)
db = Session()

# Load India jobs
csv_path = Path("data/raw/india_jobs/india_jobs_2023_2024.csv")
df = pd.read_csv(csv_path)

# Skills-per-role from pipeline
import pickle
pmi_path = Path("models/skill_pmi_matrix.pkl")
pmi = pickle.load(open(pmi_path, "rb")) if pmi_path.exists() else {}

skill_importance_path = Path("data/processed/skill_importance_by_role.json")
skill_importance = json.load(open(skill_importance_path)) if skill_importance_path.exists() else {}

print(f"Loaded {len(df)} India jobs, {len(skill_importance)} roles with skills")

# Build role descriptions
ROLE_DESCRIPTIONS = {
    "Data Scientist": "Analyzes and interprets complex data to inform business decisions. Builds ML models, runs statistical analyses, and communicates insights through visualizations.",
    "ML Engineer": "Designs, builds, and deploys machine learning systems at scale. Bridges research and production, handling data pipelines, model training, and serving infrastructure.",
    "Software Engineer": "Develops and maintains software applications. Writes clean, testable code, reviews pull requests, and collaborates with product and design teams.",
    "Backend Developer": "Builds server-side logic, APIs, and database schemas. Focuses on performance, security, and scalability of backend systems.",
    "Frontend Developer": "Creates responsive, accessible web interfaces. Works with modern JavaScript frameworks, implements UI/UX designs, and optimizes client-side performance.",
    "Full Stack Developer": "Works across both frontend and backend. Builds complete features from database schema through REST API to user interface.",
    "DevOps Engineer": "Automates infrastructure, CI/CD pipelines, and deployment processes. Bridges development and operations to enable continuous delivery.",
    "Cloud Architect": "Designs cloud-native architectures on AWS, Azure, or GCP. Ensures scalability, security, cost efficiency, and disaster recovery.",
    "Data Engineer": "Builds and maintains data pipelines, warehouses, and processing systems. Enables analysts and data scientists to access clean, reliable data.",
    "QA Engineer": "Designs and executes test plans to ensure software quality. Automates regression suites and collaborates with developers on defect resolution.",
    "Product Manager": "Defines product vision, roadmap, and requirements. Coordinates engineering, design, and business stakeholders to deliver customer value.",
    "Business Analyst": "Bridges business requirements and technical implementation. Analyzes processes, identifies improvements, and documents functional specifications.",
    "Android Developer": "Builds native Android applications using Kotlin/Java. Implements UI components, integrates APIs, and optimizes app performance.",
    "iOS Developer": "Develops native iOS applications using Swift/Objective-C. Implements Apple design guidelines and integrates device capabilities.",
    "Cybersecurity Analyst": "Monitors systems for threats, responds to incidents, and implements security controls. Conducts vulnerability assessments and penetration tests.",
    "Site Reliability Engineer": "Applies software engineering to operations. Builds automation, sets SLOs, and ensures high availability of production systems.",
    "Data Analyst": "Queries databases, builds dashboards, and delivers actionable insights from business data using SQL, Python, and BI tools.",
    "Solution Architect": "Designs end-to-end technical solutions aligned with business requirements. Advises on technology selection and system integration patterns.",
    "Technical Lead": "Leads a team of engineers technically. Reviews architecture decisions, mentors team members, and ensures delivery quality.",
    "Scrum Master": "Facilitates Agile ceremonies, removes impediments, and coaches teams on Scrum practices to improve delivery velocity.",
    "Database Administrator": "Manages database systems — installation, configuration, performance tuning, backup/recovery, and security.",
    "Network Engineer": "Designs and maintains network infrastructure including routers, switches, firewalls, and WAN/LAN configurations.",
    "Embedded Systems Engineer": "Programs microcontrollers and embedded processors for hardware products. Works with RTOS, device drivers, and low-level C/C++.",
    "UI/UX Designer": "Designs user interfaces and experiences. Conducts user research, creates wireframes and prototypes, and validates designs through usability testing.",
    "Salesforce Developer": "Customizes and extends the Salesforce platform using Apex, Lightning Web Components, and Salesforce APIs.",
    "SAP Consultant": "Implements and customizes SAP ERP modules. Configures business processes, writes ABAP programs, and trains end users.",
    "RPA Developer": "Builds robotic process automation bots using UiPath, Automation Anywhere, or Blue Prism to automate repetitive business tasks.",
    "Blockchain Developer": "Develops decentralized applications and smart contracts on blockchain platforms like Ethereum and Hyperledger.",
    "AI/ML Research Scientist": "Conducts original research on machine learning algorithms. Publishes findings and translates research into practical applications.",
    "Platform Engineer": "Builds and maintains the internal developer platform — shared services, tooling, and infrastructure abstractions.",
    "Automation Test Engineer": "Creates automated test frameworks and test scripts to validate software quality at scale.",
    "System Administrator": "Manages on-premise and cloud servers, OS configurations, user accounts, and monitoring.",
    "ETL Developer": "Designs and implements Extract-Transform-Load pipelines to move and transform data between systems.",
}

# Count postings per title for demand classification
title_counts = df["title"].value_counts().to_dict()
total_postings = len(df)

inserted_occs = 0
inserted_skills = 0

for title in df["title"].unique():
    # Check if already exists
    existing = db.query(Occupation).filter(Occupation.title == title).first()
    if existing:
        continue

    desc = ROLE_DESCRIPTIONS.get(title, f"Professional role in {title}. Requires domain expertise and collaboration in team environments.")

    occ = Occupation(
        title=title,
        description=desc,
        taxonomy_source="india_pipeline",
        aliases_json=[],
    )
    db.add(occ)
    db.flush()
    inserted_occs += 1

    # Link skills from skill_importance_by_role
    role_skills = skill_importance.get(title, [])
    for sk_data in role_skills[:20]:
        sk_name = sk_data.get("skill", "")
        if not sk_name:
            continue
        sk = db.query(Skill).filter(Skill.canonical_name == sk_name).first()
        if not sk:
            continue
        freq = sk_data.get("frequency", 1)
        total_in_role = max(1, title_counts.get(title, 1))
        importance = round(min(1.0, freq / total_in_role), 4)
        db.add(OccupationSkill(
            occupation_id=occ.id,
            skill_id=sk.id,
            importance_score=importance,
            taxonomy_source="india_pipeline",
            relationship_type="required",
        ))
        inserted_skills += 1

    # Also link job postings to this occupation
    matching_jobs = db.query(JobPosting).filter(JobPosting.title == title).all()
    for jp in matching_jobs:
        jp.occupation_id = occ.id

db.commit()
print(f"Inserted {inserted_occs} occupations, {inserted_skills} occupation-skills")

# Verify
occ_count = db.query(Occupation).count()
occ_skill_count = db.query(OccupationSkill).count()
print(f"Total occupations: {occ_count}")
print(f"Total occupation_skills: {occ_skill_count}")
db.close()
