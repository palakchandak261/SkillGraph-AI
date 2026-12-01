"""
Add all 33 India job titles as first-class occupations so students can search
"frontend developer", "devops engineer", "ml engineer" etc. and get exact matches.

Each India title gets:
- Its own Occupation row (linked to nearest ONET via onet_code)
- Job postings already linked (from INDIA_TO_ONET mapping done earlier)
- Skills from job extractions

Run: python backend/scripts/add_india_title_occupations.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import func
from sqlalchemy.orm import sessionmaker
from backend.app.db.database import engine, init_db
from backend.app.db.models import Occupation, Skill, OccupationSkill, JobPosting, JobSkill

init_db()
db = sessionmaker(bind=engine)()

INDIA_OCCUPATIONS = {
    "Frontend Developer": {
        "onet_code": "15-1254.00",
        "desc": "Builds responsive, accessible web interfaces using React, Angular, Vue.js, TypeScript, HTML, CSS. Implements UI/UX designs and optimises client-side performance.",
        "aliases": ["Frontend Engineer", "React Developer", "Angular Developer", "Vue Developer", "UI Developer", "React.js Developer", "JavaScript Developer"]
    },
    "Backend Developer": {
        "onet_code": "15-1252.00",
        "desc": "Builds server-side logic, REST APIs, and database schemas using Java, Python, Node.js, Spring Boot, Django. Focuses on performance, security, and scalability.",
        "aliases": ["Backend Engineer", "API Developer", "Java Developer", "Python Developer", "Node.js Developer", "Spring Boot Developer"]
    },
    "Full Stack Developer": {
        "onet_code": "15-1254.00",
        "desc": "Works across both frontend and backend. Builds complete features from database schema through REST API to user interface using React, Node.js, Python/Java.",
        "aliases": ["Full Stack Engineer", "MEAN Stack Developer", "MERN Stack Developer", "Full Stack Programmer"]
    },
    "Data Scientist": {
        "onet_code": "15-2051.00",
        "desc": "Analyses and interprets complex data to inform business decisions. Builds ML models, runs statistical analyses, and communicates insights through visualizations.",
        "aliases": ["Data Science Engineer", "ML Data Scientist", "Applied Scientist", "Research Scientist Data"]
    },
    "ML Engineer": {
        "onet_code": "15-2051.00",
        "desc": "Designs, builds, and deploys machine learning systems at scale. Bridges research and production — data pipelines, model training, and serving infrastructure.",
        "aliases": ["Machine Learning Engineer", "MLOps Engineer", "AI Engineer", "Deep Learning Engineer", "NLP Engineer", "Computer Vision Engineer"]
    },
    "DevOps Engineer": {
        "onet_code": "15-1244.00",
        "desc": "Automates infrastructure, CI/CD pipelines, and deployment processes. Bridges development and operations to enable continuous delivery using Docker, Kubernetes, Terraform.",
        "aliases": ["DevOps Specialist", "Infrastructure Engineer", "Release Engineer", "Build and Release Engineer", "Platform DevOps Engineer"]
    },
    "Data Engineer": {
        "onet_code": "15-1243.00",
        "desc": "Builds and maintains data pipelines, warehouses, and processing systems using Spark, Airflow, Kafka, dbt, Snowflake. Enables analysts to access clean, reliable data.",
        "aliases": ["Data Pipeline Engineer", "Big Data Engineer", "ETL Engineer", "Analytics Engineer", "Data Infrastructure Engineer"]
    },
    "Cloud Architect": {
        "onet_code": "15-1241.00",
        "desc": "Designs cloud-native architectures on AWS, Azure, or GCP. Ensures scalability, security, cost efficiency, and disaster recovery.",
        "aliases": ["Cloud Solutions Architect", "AWS Architect", "Azure Architect", "GCP Architect", "Solutions Architect Cloud"]
    },
    "QA Engineer": {
        "onet_code": "15-1253.00",
        "desc": "Designs and executes test plans to ensure software quality. Automates regression suites using Selenium, Cypress, Playwright and collaborates with developers.",
        "aliases": ["Quality Assurance Engineer", "Test Engineer", "SDET", "Quality Engineer", "Software Tester"]
    },
    "Automation Test Engineer": {
        "onet_code": "15-1253.00",
        "desc": "Creates automated test frameworks and scripts using Selenium, Cypress, Playwright, Appium to validate software quality at scale.",
        "aliases": ["Test Automation Engineer", "Automation QA", "SDET Automation", "Automated Testing Engineer"]
    },
    "Cybersecurity Analyst": {
        "onet_code": "15-1212.00",
        "desc": "Monitors systems for threats, responds to incidents, and implements security controls. Conducts vulnerability assessments and penetration tests.",
        "aliases": ["Security Analyst", "Information Security Analyst", "SOC Analyst", "Cyber Security Engineer", "Security Engineer"]
    },
    "Site Reliability Engineer": {
        "onet_code": "15-1244.00",
        "desc": "Applies software engineering to operations. Builds automation, sets SLOs, and ensures high availability of production systems using Kubernetes, Prometheus, Grafana.",
        "aliases": ["SRE", "Site Reliability", "Platform Reliability Engineer", "Infrastructure SRE"]
    },
    "Platform Engineer": {
        "onet_code": "15-1244.00",
        "desc": "Builds and maintains the internal developer platform — shared services, tooling, and infrastructure abstractions for development teams.",
        "aliases": ["Developer Platform Engineer", "Internal Platform Engineer", "Infrastructure Platform Engineer"]
    },
    "Data Analyst": {
        "onet_code": "15-1243.00",
        "desc": "Queries databases, builds dashboards, and delivers actionable insights from business data using SQL, Python, Tableau, Power BI.",
        "aliases": ["Business Data Analyst", "Analytics Analyst", "Reporting Analyst", "BI Analyst", "MIS Analyst"]
    },
    "Product Manager": {
        "onet_code": "11-3021.00",
        "desc": "Defines product vision, roadmap, and requirements. Coordinates engineering, design, and business stakeholders to deliver customer value.",
        "aliases": ["PM", "Product Owner", "Technical Product Manager", "Associate Product Manager", "APM"]
    },
    "Business Analyst": {
        "onet_code": "13-1111.00",
        "desc": "Bridges business requirements and technical implementation. Analyses processes, identifies improvements, documents functional specifications.",
        "aliases": ["BA", "Systems Analyst", "Requirements Analyst", "Functional Analyst", "IT Business Analyst"]
    },
    "Android Developer": {
        "onet_code": "15-1252.00",
        "desc": "Builds native Android applications using Kotlin/Java. Implements UI with Jetpack Compose, integrates APIs, and optimises app performance.",
        "aliases": ["Android Engineer", "Kotlin Developer", "Android App Developer", "Mobile Android Developer"]
    },
    "iOS Developer": {
        "onet_code": "15-1252.00",
        "desc": "Develops native iOS applications using Swift/SwiftUI/Objective-C. Implements Apple design guidelines and integrates device capabilities.",
        "aliases": ["iOS Engineer", "Swift Developer", "iPhone Developer", "Apple Developer", "Mobile iOS Developer"]
    },
    "Solution Architect": {
        "onet_code": "15-1241.00",
        "desc": "Designs end-to-end technical solutions aligned with business requirements. Advises on technology selection and system integration patterns.",
        "aliases": ["Enterprise Architect", "Technical Architect", "IT Architect", "Software Architect"]
    },
    "Technical Lead": {
        "onet_code": "15-1252.00",
        "desc": "Leads a team of engineers technically. Reviews architecture decisions, mentors team members, and ensures delivery quality.",
        "aliases": ["Tech Lead", "Lead Developer", "Lead Engineer", "Senior Tech Lead", "Engineering Lead"]
    },
    "Scrum Master": {
        "onet_code": "13-1082.00",
        "desc": "Facilitates Agile ceremonies, removes impediments, and coaches teams on Scrum practices to improve delivery velocity.",
        "aliases": ["Agile Coach", "Scrum Master Coach", "Agile Scrum Master", "RTE"]
    },
    "Database Administrator": {
        "onet_code": "15-1242.00",
        "desc": "Manages database systems — installation, configuration, performance tuning, backup/recovery, and security for PostgreSQL, MySQL, Oracle.",
        "aliases": ["DBA", "Database Admin", "DB Administrator", "Oracle DBA", "SQL DBA"]
    },
    "Network Engineer": {
        "onet_code": "15-1241.00",
        "desc": "Designs and maintains network infrastructure including routers, switches, firewalls, and WAN/LAN configurations.",
        "aliases": ["Network Administrator", "Network Specialist", "CCNA Engineer", "Network Infrastructure Engineer"]
    },
    "Embedded Systems Engineer": {
        "onet_code": "17-2061.00",
        "desc": "Programs microcontrollers and embedded processors for hardware products. Works with RTOS, device drivers, and low-level C/C++.",
        "aliases": ["Embedded Engineer", "Firmware Engineer", "IoT Engineer", "RTOS Developer", "Embedded Software Engineer"]
    },
    "UI/UX Designer": {
        "onet_code": "15-1255.00",
        "desc": "Designs user interfaces and experiences. Conducts user research, creates wireframes and prototypes, validates designs through usability testing.",
        "aliases": ["UX Designer", "UI Designer", "Product Designer", "Interaction Designer", "Visual Designer"]
    },
    "Salesforce Developer": {
        "onet_code": "15-1252.00",
        "desc": "Customises and extends the Salesforce platform using Apex, Lightning Web Components, and Salesforce APIs for CRM solutions.",
        "aliases": ["SFDC Developer", "Salesforce CRM Developer", "Salesforce LWC Developer", "Salesforce Apex Developer"]
    },
    "SAP Consultant": {
        "onet_code": "15-1211.00",
        "desc": "Implements and customises SAP ERP modules. Configures business processes, writes ABAP programs, and trains end users.",
        "aliases": ["SAP Developer", "SAP Functional Consultant", "SAP Technical Consultant", "SAP ABAP Developer", "SAP HANA Consultant"]
    },
    "RPA Developer": {
        "onet_code": "15-1252.00",
        "desc": "Builds robotic process automation bots using UiPath, Automation Anywhere, or Blue Prism to automate repetitive business tasks.",
        "aliases": ["RPA Engineer", "UiPath Developer", "Automation Anywhere Developer", "Blue Prism Developer", "Process Automation Engineer"]
    },
    "Blockchain Developer": {
        "onet_code": "15-1252.00",
        "desc": "Develops decentralised applications and smart contracts on blockchain platforms like Ethereum and Hyperledger.",
        "aliases": ["Smart Contract Developer", "Web3 Developer", "Solidity Developer", "DeFi Developer", "Ethereum Developer"]
    },
    "AI/ML Research Scientist": {
        "onet_code": "15-2051.00",
        "desc": "Conducts original research on ML algorithms. Publishes findings and translates research into practical AI/LLM applications.",
        "aliases": ["Research Scientist", "AI Researcher", "Machine Learning Researcher", "Applied Research Scientist", "LLM Researcher"]
    },
    "Software Engineer": {
        "onet_code": "15-1252.00",
        "desc": "Develops and maintains software applications. Writes clean, testable code, reviews pull requests, and collaborates with product and design teams.",
        "aliases": ["Software Developer", "SDE", "SDE-1", "SDE-2", "Software Development Engineer", "Application Developer", "Programmer"]
    },
    "System Administrator": {
        "onet_code": "15-1244.00",
        "desc": "Manages on-premise and cloud servers, OS configurations, user accounts, and monitoring. Ensures system uptime and security.",
        "aliases": ["SysAdmin", "Linux Administrator", "Windows Administrator", "IT Administrator", "Server Administrator"]
    },
    "ETL Developer": {
        "onet_code": "15-1243.00",
        "desc": "Designs and implements Extract-Transform-Load pipelines to move and transform data between systems using Informatica, Talend, SSIS.",
        "aliases": ["ETL Engineer", "Data Integration Developer", "Informatica Developer", "SSIS Developer", "Data Pipeline Developer"]
    },
}

# Build skill lookup
skill_map = {sk.canonical_name.lower(): sk.id for sk in db.query(Skill).all()}
onet_code_to_occ_id = {o.onet_code: o.id for o in db.query(Occupation).filter(Occupation.onet_code != None).all()}

inserted_occs = 0
updated_occs = 0
inserted_skills = 0

for title, info in INDIA_OCCUPATIONS.items():
    # Check if already exists
    existing = db.query(Occupation).filter(Occupation.title == title).first()

    if existing:
        # Update aliases
        existing.aliases_json = info["aliases"]
        updated_occs += 1
        occ = existing
    else:
        occ = Occupation(
            title=title,
            onet_code=info["onet_code"],
            description=info["desc"],
            taxonomy_source="india_pipeline",
            aliases_json=info["aliases"],
        )
        db.add(occ)
        db.flush()
        inserted_occs += 1

    # Link job postings to this occupation
    matching_jobs = db.query(JobPosting).filter(JobPosting.title == title).all()
    for jp in matching_jobs:
        jp.occupation_id = occ.id

    # Link skills from job extractions
    jp_ids = [j.id for j in matching_jobs]
    if jp_ids:
        total = max(1, len(jp_ids))
        skill_counts = (
            db.query(Skill.id, Skill.canonical_name, func.count(JobSkill.id).label("c"))
            .join(JobSkill, Skill.id == JobSkill.skill_id)
            .filter(JobSkill.job_id.in_(jp_ids))
            .group_by(Skill.id, Skill.canonical_name)
            .all()
        )
        existing_links = {
            (r.occupation_id, r.skill_id)
            for r in db.query(OccupationSkill.occupation_id, OccupationSkill.skill_id)
            .filter(OccupationSkill.occupation_id == occ.id).all()
        }
        for sk_id, sk_name, cnt in skill_counts:
            if (occ.id, sk_id) in existing_links:
                continue
            importance = round(min(1.0, cnt / total), 4)
            db.add(OccupationSkill(
                occupation_id=occ.id, skill_id=sk_id,
                importance_score=importance,
                taxonomy_source="india_pipeline",
                relationship_type="empirical_demand",
            ))
            inserted_skills += 1

db.commit()

print(f"Inserted new: {inserted_occs} occupations")
print(f"Updated aliases: {updated_occs} occupations")
print(f"Inserted occupation-skills: {inserted_skills}")
print(f"Total occupations: {db.query(Occupation).count()}")
print(f"Total occupation_skills: {db.query(OccupationSkill).count()}")

# Verify searches
print("\nVerification:")
for q in ["frontend", "frontend developer", "devops", "ml engineer", "react developer", "data scientist", "python developer"]:
    results = db.query(Occupation).filter(
        Occupation.title.ilike(f"%{q}%")
    ).all()
    alias_results = db.query(Occupation).filter(
        Occupation.aliases_json.cast(__import__("sqlalchemy").String).ilike(f"%{q}%")
    ).all()
    total = len(set([r.id for r in results + alias_results]))
    print(f"  '{q}' → {total} matches (title+alias)")

db.close()
print("Done.")
