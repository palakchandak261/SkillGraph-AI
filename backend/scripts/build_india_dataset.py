"""
build_india_dataset.py
======================
Generates a production-quality synthetic Indian job-market dataset (5 000 records),
runs full EDA, and saves artefacts.

Run from project root:
    python backend/scripts/build_india_dataset.py

Distribution sources
--------------------
- NASSCOM Tech Sector Annual Report 2024  → job-title proportions, industry mix
- Naukri JobSpeak Index 2024              → city-wise demand, monthly posting trends
- LinkedIn India Workforce Report 2024    → seniority / experience distribution
- AmbitionBox / Glassdoor India 2024      → role × seniority salary ranges (LPA)

All choices are documented inline with [SOURCE: ...] comments.
"""

import json
import os
import random
import sys
import uuid
import warnings
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# 0. Paths
# ---------------------------------------------------------------------------
# Support running from project root *or* from backend/scripts/
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR      = PROJECT_ROOT / "data"
RAW_DIR       = DATA_DIR / "raw" / "india_jobs"
REPORTS_DIR   = DATA_DIR / "reports"
EDA_PLOTS_DIR = REPORTS_DIR / "eda"

for d in (RAW_DIR, REPORTS_DIR, EDA_PLOTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

OUTPUT_CSV    = RAW_DIR / "india_jobs_2023_2024.csv"
EDA_JSON      = REPORTS_DIR / "eda_india_report.json"

# ---------------------------------------------------------------------------
# 1. Reproducibility
# ---------------------------------------------------------------------------
SEED     = 42
N_RECORDS = 5_000
rng = np.random.default_rng(SEED)
# Python random is used only for UUID generation (numpy integers max is int64)
py_rng = random.Random(SEED)

# ---------------------------------------------------------------------------
# 2. Job titles  [SOURCE: NASSCOM Tech Sector Report 2024 – hiring proportion table]
#    Proportions approximate the share of open roles reported by NASSCOM.
# ---------------------------------------------------------------------------
TITLE_WEIGHTS = {
    "Software Engineer":        0.130,
    "Backend Developer":        0.085,
    "Full Stack Developer":     0.080,
    "Frontend Developer":       0.065,
    "Data Scientist":           0.075,
    "ML Engineer":              0.055,
    "Data Engineer":            0.055,
    "DevOps Engineer":          0.055,
    "Cloud Architect":          0.030,
    "QA Engineer":              0.055,
    "Product Manager":          0.040,
    "Business Analyst":         0.045,
    "Android Developer":        0.030,
    "iOS Developer":            0.015,
    "Cybersecurity Analyst":    0.025,
    "Site Reliability Engineer":0.025,
    "Data Analyst":             0.040,
    "Solution Architect":       0.020,
    "Technical Lead":           0.020,
    "Scrum Master":             0.010,
    "Database Administrator":   0.010,
    "Network Engineer":         0.010,
    "Embedded Systems Engineer":0.008,
    "UI/UX Designer":           0.012,
    "Salesforce Developer":     0.008,
    "SAP Consultant":           0.012,
    "RPA Developer":            0.006,
    "Blockchain Developer":     0.004,
    "AI/ML Research Scientist": 0.012,
    "Platform Engineer":        0.010,
    "Automation Test Engineer": 0.015,
    "System Administrator":     0.008,
    "ETL Developer":            0.010,
}
TITLES = list(TITLE_WEIGHTS.keys())
TITLE_PROBS = np.array(list(TITLE_WEIGHTS.values()))
TITLE_PROBS /= TITLE_PROBS.sum()   # normalise to sum=1

# ---------------------------------------------------------------------------
# 3. Companies  [SOURCE: NASSCOM member directory + Naukri employer search volume]
#    Weights ≈ relative share of open tech postings each company contributes.
# ---------------------------------------------------------------------------
COMPANY_WEIGHTS = {
    # IT Services majors
    "TCS":                0.085,
    "Infosys":            0.075,
    "Wipro":              0.065,
    "HCL Technologies":   0.055,
    "Tech Mahindra":      0.045,
    "Cognizant":          0.045,
    "Capgemini India":    0.040,
    "Accenture India":    0.040,
    "IBM India":          0.030,
    "LTIMindtree":        0.030,
    "Mphasis":            0.020,
    "Persistent Systems": 0.018,
    "L&T Technology Services": 0.015,
    "Hexaware Technologies":   0.012,
    "Cyient":             0.010,
    # Global product companies with large India centres
    "Microsoft India":    0.025,
    "Google India":       0.020,
    "Amazon India":       0.025,
    "Oracle India":       0.018,
    "SAP India":          0.015,
    "Adobe India":        0.012,
    "Cisco India":        0.010,
    "Intel India":        0.010,
    "Qualcomm India":     0.008,
    "VMware India":       0.008,
    # Indian product / startup unicorns
    "Flipkart":           0.018,
    "Swiggy":             0.012,
    "Zomato":             0.012,
    "Ola":                0.010,
    "Paytm":              0.012,
    "Razorpay":           0.010,
    "CRED":               0.006,
    "PhonePe":            0.010,
    "Meesho":             0.006,
    "Dream11":            0.005,
    "BYJU's":             0.010,
    "Unacademy":          0.005,
    "Freshworks":         0.012,
    "Zoho":               0.012,
    "Chargebee":          0.005,
    "Postman":            0.004,
    # Analytics & consulting
    "Mu Sigma":           0.010,
    "Fractal Analytics":  0.008,
    "Tiger Analytics":    0.006,
    "ThoughtWorks India": 0.008,
    "Deloitte India":     0.010,
    "PwC India":          0.008,
    "EY India":           0.007,
    "KPMG India":         0.006,
    # BFSI tech
    "HDFC Bank Tech":     0.008,
    "ICICI Bank Tech":    0.007,
    "Kotak Mahindra Bank":0.005,
}
COMPANIES = list(COMPANY_WEIGHTS.keys())
COMPANY_PROBS = np.array(list(COMPANY_WEIGHTS.values()))
COMPANY_PROBS /= COMPANY_PROBS.sum()

# ---------------------------------------------------------------------------
# 4. Locations  [SOURCE: Naukri JobSpeak Index 2024 – city-wise demand share]
# ---------------------------------------------------------------------------
LOCATION_WEIGHTS = {
    "Bengaluru":  0.35,
    "Hyderabad":  0.18,
    "Pune":       0.14,
    "Chennai":    0.10,
    "Delhi NCR":  0.10,
    "Mumbai":     0.07,
    "Noida":      0.04,
    "Remote":     0.02,
}
LOCATIONS = list(LOCATION_WEIGHTS.keys())
LOC_PROBS = np.array(list(LOCATION_WEIGHTS.values()))
LOC_PROBS /= LOC_PROBS.sum()

# ---------------------------------------------------------------------------
# 5. Industry  [SOURCE: NASSCOM sector contribution to tech hiring 2024]
# ---------------------------------------------------------------------------
INDUSTRY_WEIGHTS = {
    "IT Services":      0.30,
    "Product/Startup":  0.20,
    "BFSI":             0.12,
    "E-commerce":       0.10,
    "Fintech":          0.08,
    "EdTech":           0.05,
    "HealthTech":       0.05,
    "Consulting":       0.07,
    "Telecom":          0.03,
}
INDUSTRIES = list(INDUSTRY_WEIGHTS.keys())
IND_PROBS = np.array(list(INDUSTRY_WEIGHTS.values()))
IND_PROBS /= IND_PROBS.sum()

# ---------------------------------------------------------------------------
# 6. Employment type  [SOURCE: LinkedIn India Workforce Report 2024]
# ---------------------------------------------------------------------------
EMP_TYPE_WEIGHTS = {"Full-time": 0.85, "Contract": 0.10, "Internship": 0.05}
EMP_TYPES = list(EMP_TYPE_WEIGHTS.keys())
EMP_PROBS = np.array(list(EMP_TYPE_WEIGHTS.values()))

# ---------------------------------------------------------------------------
# 7. Education
# ---------------------------------------------------------------------------
EDU_WEIGHTS = {
    "B.Tech/B.E.":  0.45,
    "M.Tech":       0.20,
    "BCA":          0.08,
    "MCA":          0.12,
    "B.Sc CS":      0.08,
    "MBA Tech":     0.07,
}
EDUCATIONS = list(EDU_WEIGHTS.keys())
EDU_PROBS = np.array(list(EDU_WEIGHTS.values()))

# ---------------------------------------------------------------------------
# 8. Seniority bands  [SOURCE: LinkedIn India Workforce Report 2024]
# ---------------------------------------------------------------------------
#   Fresher 0-2 yrs : 25%  | Junior 2-4 yrs : 30%
#   Mid     4-7 yrs : 25%  | Senior 7-12 yrs: 15%
#   Lead   12+ yrs  :  5%
SENIORITY_BANDS = [
    # (label,     exp_min_range, exp_max_range, weight)
    ("fresher",   (0, 1),        (1, 2),        0.25),
    ("junior",    (2, 3),        (3, 4),        0.30),
    ("mid",       (4, 5),        (5, 7),        0.25),
    ("senior",    (7, 8),        (9, 12),       0.15),
    ("lead",      (12, 14),      (15, 20),      0.05),
]
SENIORITY_LABELS  = [b[0] for b in SENIORITY_BANDS]
SENIORITY_PROBS   = np.array([b[3] for b in SENIORITY_BANDS])

# ---------------------------------------------------------------------------
# 9. Salary ranges (LPA) per title × seniority
#    [SOURCE: AmbitionBox / Glassdoor India 2024 median/range data]
#    Format: { title: { seniority: (min_lpa, max_lpa) } }
#    For titles not explicitly listed a default table is used.
# ---------------------------------------------------------------------------
SALARY_TABLE = {
    "Data Scientist": {
        "fresher": (6, 12),  "junior": (12, 18), "mid": (18, 28),
        "senior": (28, 48),  "lead":   (45, 70),
    },
    "ML Engineer": {
        "fresher": (7, 14),  "junior": (14, 22), "mid": (20, 32),
        "senior": (30, 55),  "lead":   (50, 80),
    },
    "AI/ML Research Scientist": {
        "fresher": (8, 16),  "junior": (15, 25), "mid": (22, 38),
        "senior": (35, 60),  "lead":   (55, 90),
    },
    "Data Engineer": {
        "fresher": (5, 10),  "junior": (10, 16), "mid": (16, 26),
        "senior": (25, 45),  "lead":   (40, 65),
    },
    "Data Analyst": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (12, 20),
        "senior": (18, 32),  "lead":   (28, 48),
    },
    "Software Engineer": {
        "fresher": (4, 8),   "junior": (8, 15),  "mid": (14, 24),
        "senior": (22, 40),  "lead":   (35, 60),
    },
    "Backend Developer": {
        "fresher": (4, 9),   "junior": (9, 16),  "mid": (15, 25),
        "senior": (24, 42),  "lead":   (38, 62),
    },
    "Frontend Developer": {
        "fresher": (3, 7),   "junior": (7, 13),  "mid": (12, 20),
        "senior": (18, 32),  "lead":   (28, 50),
    },
    "Full Stack Developer": {
        "fresher": (4, 9),   "junior": (9, 16),  "mid": (15, 26),
        "senior": (24, 42),  "lead":   (38, 62),
    },
    "DevOps Engineer": {
        "fresher": (5, 10),  "junior": (10, 18), "mid": (16, 28),
        "senior": (25, 45),  "lead":   (40, 68),
    },
    "Cloud Architect": {
        "fresher": (6, 12),  "junior": (12, 20), "mid": (20, 35),
        "senior": (32, 55),  "lead":   (50, 80),
    },
    "Platform Engineer": {
        "fresher": (5, 10),  "junior": (10, 18), "mid": (16, 28),
        "senior": (25, 45),  "lead":   (40, 68),
    },
    "Site Reliability Engineer": {
        "fresher": (5, 10),  "junior": (10, 18), "mid": (16, 28),
        "senior": (25, 45),  "lead":   (40, 68),
    },
    "QA Engineer": {
        "fresher": (3, 6),   "junior": (6, 11),  "mid": (10, 18),
        "senior": (16, 28),  "lead":   (24, 40),
    },
    "Automation Test Engineer": {
        "fresher": (3, 7),   "junior": (7, 13),  "mid": (12, 20),
        "senior": (18, 32),  "lead":   (28, 48),
    },
    "Product Manager": {
        "fresher": (8, 15),  "junior": (15, 25), "mid": (22, 38),
        "senior": (35, 60),  "lead":   (55, 90),
    },
    "Business Analyst": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (13, 22),
        "senior": (20, 35),  "lead":   (30, 52),
    },
    "Android Developer": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (13, 22),
        "senior": (20, 36),  "lead":   (32, 55),
    },
    "iOS Developer": {
        "fresher": (4, 9),   "junior": (9, 15),  "mid": (14, 24),
        "senior": (22, 38),  "lead":   (34, 58),
    },
    "Cybersecurity Analyst": {
        "fresher": (5, 10),  "junior": (10, 18), "mid": (16, 28),
        "senior": (25, 45),  "lead":   (40, 65),
    },
    "Solution Architect": {
        "fresher": (7, 14),  "junior": (14, 22), "mid": (20, 35),
        "senior": (32, 55),  "lead":   (50, 80),
    },
    "Technical Lead": {
        "fresher": (5, 10),  "junior": (10, 18), "mid": (16, 28),
        "senior": (26, 45),  "lead":   (40, 68),
    },
    "Scrum Master": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (13, 22),
        "senior": (20, 35),  "lead":   (30, 50),
    },
    "Database Administrator": {
        "fresher": (3, 7),   "junior": (7, 13),  "mid": (12, 20),
        "senior": (18, 32),  "lead":   (28, 48),
    },
    "Network Engineer": {
        "fresher": (3, 6),   "junior": (6, 11),  "mid": (10, 18),
        "senior": (16, 28),  "lead":   (24, 42),
    },
    "Embedded Systems Engineer": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (13, 22),
        "senior": (20, 36),  "lead":   (32, 55),
    },
    "UI/UX Designer": {
        "fresher": (3, 7),   "junior": (7, 13),  "mid": (12, 20),
        "senior": (18, 32),  "lead":   (28, 50),
    },
    "Salesforce Developer": {
        "fresher": (4, 8),   "junior": (8, 15),  "mid": (14, 24),
        "senior": (22, 38),  "lead":   (35, 58),
    },
    "SAP Consultant": {
        "fresher": (4, 8),   "junior": (8, 15),  "mid": (14, 24),
        "senior": (22, 38),  "lead":   (35, 58),
    },
    "RPA Developer": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (13, 22),
        "senior": (20, 35),  "lead":   (30, 50),
    },
    "Blockchain Developer": {
        "fresher": (5, 10),  "junior": (10, 18), "mid": (16, 28),
        "senior": (25, 45),  "lead":   (40, 65),
    },
    "ETL Developer": {
        "fresher": (4, 8),   "junior": (8, 14),  "mid": (12, 20),
        "senior": (18, 32),  "lead":   (28, 48),
    },
    "System Administrator": {
        "fresher": (3, 6),   "junior": (6, 11),  "mid": (10, 17),
        "senior": (15, 26),  "lead":   (22, 38),
    },
}
# Default for any title not in table
DEFAULT_SALARY = {
    "fresher": (4, 8),  "junior": (8, 14), "mid": (13, 22),
    "senior": (20, 35), "lead":  (30, 52),
}

# ---------------------------------------------------------------------------
# 10. Skills per role  [SOURCE: Naukri / LinkedIn job postings skill tags 2024]
# ---------------------------------------------------------------------------
ROLE_SKILLS = {
    "Data Scientist": {
        "core": ["Python", "Machine Learning", "SQL", "Pandas", "NumPy",
                 "Scikit-learn", "Statistics", "Data Visualization"],
        "optional": ["TensorFlow", "PyTorch", "Tableau", "Power BI",
                     "Feature Engineering", "NLP", "PySpark", "R",
                     "Deep Learning", "Keras", "XGBoost", "LightGBM",
                     "Hypothesis Testing", "A/B Testing"],
    },
    "ML Engineer": {
        "core": ["Python", "TensorFlow", "PyTorch", "Docker", "REST APIs",
                 "MLflow", "CI/CD"],
        "optional": ["Kubernetes", "AWS", "GCP", "Apache Spark", "Kafka",
                     "Kubeflow", "Airflow", "FastAPI", "ONNX", "Redis",
                     "Azure ML", "Feature Store", "Model Monitoring"],
    },
    "AI/ML Research Scientist": {
        "core": ["Python", "PyTorch", "TensorFlow", "Deep Learning", "Statistics",
                 "Research", "NLP"],
        "optional": ["Reinforcement Learning", "Computer Vision", "Transformers",
                     "CUDA", "JAX", "LaTeX", "Hugging Face", "Distributed Training",
                     "MLflow", "LLMs", "Generative AI"],
    },
    "Software Engineer": {
        "core": ["Python", "Data Structures", "Algorithms", "SQL", "Git",
                 "REST APIs", "System Design"],
        "optional": ["Java", "Go", "Microservices", "Docker", "Kafka",
                     "Redis", "Spring Boot", "gRPC", "GraphQL",
                     "AWS", "PostgreSQL", "Elasticsearch"],
    },
    "Backend Developer": {
        "core": ["Java", "Python", "SQL", "REST APIs", "Docker", "Git"],
        "optional": ["Spring Boot", "Django", "Node.js", "Express",
                     "Kafka", "Redis", "NoSQL", "MongoDB", "PostgreSQL",
                     "Microservices", "RabbitMQ", "gRPC", "AWS", "Kubernetes"],
    },
    "Frontend Developer": {
        "core": ["React", "JavaScript", "TypeScript", "HTML", "CSS", "Git"],
        "optional": ["Redux", "Next.js", "Vue.js", "Tailwind CSS",
                     "Jest", "Cypress", "Webpack", "GraphQL",
                     "React Query", "Storybook", "Figma"],
    },
    "Full Stack Developer": {
        "core": ["React", "Node.js", "SQL", "REST APIs", "Docker", "Git"],
        "optional": ["TypeScript", "Python", "Java", "MongoDB", "PostgreSQL",
                     "Next.js", "GraphQL", "Redis", "AWS",
                     "Microservices", "CI/CD", "Tailwind CSS"],
    },
    "DevOps Engineer": {
        "core": ["Docker", "Kubernetes", "CI/CD", "Linux", "Shell Scripting",
                 "Git", "Terraform"],
        "optional": ["AWS", "Azure", "GCP", "Ansible", "Jenkins",
                     "Prometheus", "Grafana", "ELK Stack", "Helm",
                     "ArgoCD", "Vault", "Nginx", "Istio"],
    },
    "Cloud Architect": {
        "core": ["AWS", "Azure", "GCP", "Terraform", "Kubernetes",
                 "Microservices", "Security"],
        "optional": ["Cost Optimization", "Serverless", "Docker",
                     "Networking", "IAM", "CDK", "Service Mesh",
                     "Multi-cloud", "FinOps", "Site Reliability"],
    },
    "Platform Engineer": {
        "core": ["Kubernetes", "Docker", "Terraform", "CI/CD", "Linux",
                 "Python", "Git"],
        "optional": ["AWS", "GCP", "Helm", "ArgoCD", "Prometheus",
                     "Grafana", "Vault", "Service Mesh", "Istio"],
    },
    "Site Reliability Engineer": {
        "core": ["Linux", "Python", "Kubernetes", "Monitoring", "CI/CD",
                 "Docker", "Shell Scripting"],
        "optional": ["AWS", "GCP", "Prometheus", "Grafana", "PagerDuty",
                     "Chaos Engineering", "SLO/SLA", "Terraform", "Ansible"],
    },
    "QA Engineer": {
        "core": ["Selenium", "Java", "SQL", "Manual Testing", "JIRA",
                 "API Testing"],
        "optional": ["Python", "Cypress", "JUnit", "TestNG", "Postman",
                     "BDD", "Cucumber", "Performance Testing",
                     "JMeter", "Mobile Testing", "CI/CD"],
    },
    "Automation Test Engineer": {
        "core": ["Selenium", "Python", "API Testing", "CI/CD", "Git",
                 "Postman"],
        "optional": ["Cypress", "Playwright", "Java", "JMeter",
                     "Appium", "Docker", "BDD", "Cucumber", "Robot Framework"],
    },
    "Data Engineer": {
        "core": ["Python", "SQL", "Apache Spark", "Airflow", "Data Pipelines",
                 "ETL"],
        "optional": ["Kafka", "AWS", "GCP", "BigQuery", "Snowflake",
                     "DBT", "Delta Lake", "Hadoop", "Redshift",
                     "dbt", "Flink", "Hive"],
    },
    "ETL Developer": {
        "core": ["SQL", "ETL", "Python", "Data Warehousing", "Informatica"],
        "optional": ["Talend", "SSIS", "Pentaho", "Spark", "AWS Glue",
                     "Snowflake", "Oracle", "Shell Scripting"],
    },
    "Data Analyst": {
        "core": ["SQL", "Python", "Excel", "Tableau", "Power BI",
                 "Data Visualization"],
        "optional": ["R", "Google Analytics", "Pandas", "Statistics",
                     "Looker", "A/B Testing", "DAX", "BigQuery"],
    },
    "Product Manager": {
        "core": ["Product Strategy", "Roadmapping", "User Research", "SQL",
                 "Agile", "JIRA"],
        "optional": ["A/B Testing", "Analytics", "Figma", "Data Analysis",
                     "Stakeholder Management", "OKRs", "Mixpanel",
                     "Go-to-Market", "Pricing"],
    },
    "Business Analyst": {
        "core": ["SQL", "Excel", "Requirements Gathering", "JIRA",
                 "Business Analysis", "Data Analysis"],
        "optional": ["Power BI", "Tableau", "Python", "Process Mapping",
                     "Agile", "Stakeholder Management", "BPMN",
                     "Visio", "SWOT Analysis"],
    },
    "Android Developer": {
        "core": ["Kotlin", "Java", "Android SDK", "REST APIs", "Git"],
        "optional": ["Jetpack Compose", "MVVM", "Room DB", "Firebase",
                     "RxJava", "Coroutines", "Dagger/Hilt",
                     "Unit Testing", "CI/CD"],
    },
    "iOS Developer": {
        "core": ["Swift", "Objective-C", "Xcode", "UIKit", "REST APIs", "Git"],
        "optional": ["SwiftUI", "Core Data", "Firebase", "RxSwift",
                     "Combine", "MVVM", "Unit Testing", "CI/CD"],
    },
    "Cybersecurity Analyst": {
        "core": ["Network Security", "Linux", "SIEM", "Vulnerability Assessment",
                 "Incident Response"],
        "optional": ["Python", "Penetration Testing", "OWASP", "Firewalls",
                     "SOC", "Threat Intelligence", "AWS Security",
                     "Zero Trust", "ISO 27001"],
    },
    "Solution Architect": {
        "core": ["System Design", "Cloud Architecture", "Microservices",
                 "SQL", "REST APIs"],
        "optional": ["AWS", "Azure", "Docker", "Kubernetes",
                     "API Gateway", "Security", "Terraform",
                     "Enterprise Architecture", "SOA"],
    },
    "Technical Lead": {
        "core": ["System Design", "Python", "Java", "Code Review", "Mentoring",
                 "Agile"],
        "optional": ["Microservices", "Docker", "Kubernetes", "CI/CD",
                     "SQL", "REST APIs", "Cloud", "DevOps"],
    },
    "Scrum Master": {
        "core": ["Agile", "Scrum", "JIRA", "Sprint Planning", "Retrospectives"],
        "optional": ["Kanban", "SAFe", "Confluence", "Stakeholder Management",
                     "Risk Management", "Team Coaching"],
    },
    "Database Administrator": {
        "core": ["Oracle", "SQL Server", "MySQL", "PostgreSQL", "Performance Tuning",
                 "Backup and Recovery"],
        "optional": ["MongoDB", "Redis", "Shell Scripting", "Linux",
                     "AWS RDS", "High Availability", "Replication"],
    },
    "Network Engineer": {
        "core": ["Cisco", "Routing", "Switching", "TCP/IP", "Firewalls", "Linux"],
        "optional": ["SD-WAN", "MPLS", "VPN", "AWS Networking",
                     "Wireshark", "BGP/OSPF", "Network Automation", "Python"],
    },
    "Embedded Systems Engineer": {
        "core": ["C", "C++", "RTOS", "Microcontrollers", "Embedded Linux"],
        "optional": ["ARM", "FPGA", "Device Drivers", "Python",
                     "CAN Bus", "MQTT", "IoT", "Assembly"],
    },
    "UI/UX Designer": {
        "core": ["Figma", "User Research", "Wireframing", "Prototyping",
                 "Design Systems"],
        "optional": ["Adobe XD", "Sketch", "HTML/CSS", "Usability Testing",
                     "Motion Design", "Accessibility", "Zeplin"],
    },
    "Salesforce Developer": {
        "core": ["Salesforce", "Apex", "Lightning Web Components", "SOQL",
                 "REST APIs"],
        "optional": ["Visualforce", "Integration", "Pardot", "Marketing Cloud",
                     "CI/CD", "Git", "Service Cloud"],
    },
    "SAP Consultant": {
        "core": ["SAP", "ABAP", "SAP HANA", "Business Processes", "SQL"],
        "optional": ["SAP Fiori", "SAP S/4HANA", "SAP BTP", "Integration",
                     "SAP MM", "SAP SD", "SAP FI"],
    },
    "RPA Developer": {
        "core": ["UiPath", "Automation Anywhere", "Blue Prism", "Python",
                 "Process Automation"],
        "optional": ["Power Automate", "Bot Framework", "SQL",
                     "API Integration", "VBA", "JIRA"],
    },
    "Blockchain Developer": {
        "core": ["Solidity", "Ethereum", "Smart Contracts", "Web3.js",
                 "Blockchain Fundamentals"],
        "optional": ["Hyperledger", "NFT", "DeFi", "Truffle",
                     "IPFS", "Python", "Rust", "Layer 2"],
    },
    "System Administrator": {
        "core": ["Linux", "Windows Server", "Shell Scripting", "Networking",
                 "Active Directory"],
        "optional": ["AWS", "Azure", "Ansible", "Puppet", "Docker",
                     "Virtualization", "VMware", "Monitoring"],
    },
}

DEFAULT_SKILLS = {
    "core": ["Communication", "SQL", "Git", "Agile", "Linux"],
    "optional": ["Python", "Docker", "JIRA", "Confluence", "REST APIs"],
}

# ---------------------------------------------------------------------------
# 11. Job description templates
# ---------------------------------------------------------------------------
JD_TEMPLATES = [
    (
        "We are hiring a {title} at {company} in {location}. "
        "You will work with {skill1}, {skill2}, and {skill3} to build scalable solutions. "
        "Required experience: {exp_min}–{exp_max} years. "
        "Key responsibilities include designing, developing, and maintaining systems. "
        "You will collaborate with cross-functional teams in an Agile environment."
    ),
    (
        "{company} is looking for an experienced {title} to join our {industry} division in {location}. "
        "Must have strong proficiency in {skill1} and {skill2}. "
        "Experience with {skill3} is a plus. "
        "{exp_min}+ years of hands-on experience required. "
        "You will own end-to-end delivery of features and mentor junior team members."
    ),
    (
        "Join {company} as a {title} and work on cutting-edge {industry} products. "
        "Location: {location}. CTC: {salary_min}–{salary_max} LPA. "
        "Core skills needed: {skill1}, {skill2}, {skill3}. "
        "You should have {exp_min}–{exp_max} years of relevant experience. "
        "We offer a collaborative culture, flexible working, and strong career growth."
    ),
    (
        "Exciting opportunity for a {title} at {company}. "
        "This role requires expertise in {skill1} and {skill2}. "
        "Experience range: {exp_min}–{exp_max} years. Location: {location}. "
        "You will design and implement {industry} solutions, "
        "drive technical decisions, and collaborate with product and business teams."
    ),
    (
        "{company} is expanding its engineering team and seeks a talented {title}. "
        "Required skills: {skill1}, {skill2}, {skill3}. "
        "{exp_min}–{exp_max} years of experience in {industry} domain preferred. "
        "Role based in {location}. "
        "Responsibilities include architecture reviews, code quality, and delivery ownership."
    ),
]

# ---------------------------------------------------------------------------
# 12. Date range  [SOURCE: Naukri monthly posting trends Jan 2023 – Oct 2024]
#     Monthly hiring volume follows a rough seasonal pattern:
#     Q1 (Jan-Mar): moderate ramp-up after appraisal cycle
#     Q2 (Apr-Jun): peak hiring post-appraisal
#     Q3 (Jul-Sep): steady
#     Q4 (Oct-Dec): slight dip
# ---------------------------------------------------------------------------
DATE_START = date(2023, 1, 1)
DATE_END   = date(2024, 10, 31)

# Build monthly weights over the 22-month window
_months = []
_month_weights = []
d = DATE_START.replace(day=1)
while d <= DATE_END:
    _months.append(d)
    # Seasonal boost: Apr-Jun = 1.3×, Jan-Mar = 1.1×, rest = 1.0×
    if d.month in (4, 5, 6):
        w = 1.3
    elif d.month in (1, 2, 3):
        w = 1.1
    else:
        w = 1.0
    # 2024 is a growth year (NASSCOM 7% YoY): add 10% boost for 2024 months
    if d.year == 2024:
        w *= 1.10
    _month_weights.append(w)
    # Advance one month
    if d.month == 12:
        d = d.replace(year=d.year + 1, month=1)
    else:
        d = d.replace(month=d.month + 1)

MONTHS       = _months
MONTH_WEIGHTS = np.array(_month_weights)
MONTH_WEIGHTS /= MONTH_WEIGHTS.sum()


# ---------------------------------------------------------------------------
# 13. Record generation helpers
# ---------------------------------------------------------------------------

def pick_skills(title: str, n_skills: int) -> list:
    """Return n_skills skills for a role, always including all core skills."""
    mapping = ROLE_SKILLS.get(title, DEFAULT_SKILLS)
    core    = mapping["core"].copy()
    optional = mapping["optional"].copy()

    # Shuffle optional and pick enough to reach n_skills
    rng.shuffle(optional)
    need_optional = max(0, n_skills - len(core))
    selected = core + optional[:need_optional]
    # If core already exceeds n_skills, trim
    if len(selected) > n_skills:
        selected = selected[:n_skills]
    return selected


def make_jd(title, company, location, industry, exp_min, exp_max,
            salary_min, salary_max, skills) -> str:
    template = JD_TEMPLATES[rng.integers(0, len(JD_TEMPLATES))]
    s = skills if len(skills) >= 3 else skills + ["relevant tools"] * (3 - len(skills))
    return template.format(
        title=title,
        company=company,
        location=location,
        industry=industry,
        exp_min=exp_min,
        exp_max=exp_max,
        salary_min=salary_min,
        salary_max=salary_max,
        skill1=s[0],
        skill2=s[1],
        skill3=s[2],
    )


def random_date_in_month(month_date: date) -> date:
    """Return a random calendar day within the given month."""
    if month_date.month == 12:
        end = date(month_date.year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(month_date.year, month_date.month + 1, 1) - timedelta(days=1)
    day_offset = rng.integers(0, (end - month_date).days + 1)
    return month_date + timedelta(days=int(day_offset))


# ---------------------------------------------------------------------------
# 14. Main generation loop
# ---------------------------------------------------------------------------

def generate_dataset(n: int = N_RECORDS) -> pd.DataFrame:
    print(f"[INFO] Generating {n:,} records …")

    # Pre-sample seniority for all records
    seniority_idx = rng.choice(len(SENIORITY_BANDS), size=n, p=SENIORITY_PROBS)

    rows = []
    for i in range(n):
        band_label, exp_min_r, exp_max_r, _ = SENIORITY_BANDS[seniority_idx[i]][0], \
                                               SENIORITY_BANDS[seniority_idx[i]][1], \
                                               SENIORITY_BANDS[seniority_idx[i]][2], \
                                               SENIORITY_BANDS[seniority_idx[i]][3]

        title    = TITLES[rng.choice(len(TITLES), p=TITLE_PROBS)]
        company  = COMPANIES[rng.choice(len(COMPANIES), p=COMPANY_PROBS)]
        location = LOCATIONS[rng.choice(len(LOCATIONS), p=LOC_PROBS)]
        industry = INDUSTRIES[rng.choice(len(INDUSTRIES), p=IND_PROBS)]
        emp_type = EMP_TYPES[rng.choice(len(EMP_TYPES), p=EMP_PROBS)]
        education = EDUCATIONS[rng.choice(len(EDUCATIONS), p=EDU_PROBS)]

        # Experience
        exp_min = int(rng.integers(exp_min_r[0], exp_min_r[1] + 1))
        exp_max = int(rng.integers(max(exp_min + 1, exp_max_r[0]),
                                   exp_max_r[1] + 1))

        # Salary
        s_table = SALARY_TABLE.get(title, DEFAULT_SALARY)
        s_range = s_table[band_label]
        sal_min = round(float(rng.uniform(s_range[0], s_range[0] + (s_range[1] - s_range[0]) * 0.4)), 1)
        sal_max = round(float(rng.uniform(s_range[0] + (s_range[1] - s_range[0]) * 0.4,
                                          s_range[1])), 1)
        if sal_max <= sal_min:
            sal_max = round(sal_min + 1.5, 1)

        # Skills
        n_skills = int(rng.integers(4, 13))
        skills   = pick_skills(title, n_skills)

        # Date
        month_date = MONTHS[rng.choice(len(MONTHS), p=MONTH_WEIGHTS)]
        posted     = random_date_in_month(month_date)

        # Remote
        remote = bool(rng.random() < 0.20)

        # Job description
        jd = make_jd(title, company, location, industry,
                     exp_min, exp_max, sal_min, sal_max, skills)

        rows.append({
            "job_id":           str(uuid.UUID(int=py_rng.getrandbits(128))),
            "title":            title,
            "company":          company,
            "location":         location,
            "experience_min":   exp_min,
            "experience_max":   exp_max,
            "salary_min_lpa":   sal_min,
            "salary_max_lpa":   sal_max,
            "industry":         industry,
            "employment_type":  emp_type,
            "skills_required":  json.dumps(skills),
            "job_description":  jd,
            "posted_date":      posted.isoformat(),
            "education":        education,
            "remote_allowed":   remote,
            "seniority_band":   band_label,
        })

    df = pd.DataFrame(rows)
    print(f"[INFO] Dataset shape: {df.shape}")
    return df


# ---------------------------------------------------------------------------
# 15. EDA
# ---------------------------------------------------------------------------

def run_eda(df: pd.DataFrame) -> dict:
    """Compute EDA metrics and return as a dict."""
    print("[INFO] Running EDA …")

    df["posted_date"] = pd.to_datetime(df["posted_date"])

    # Skills flat list
    all_skills = []
    for s in df["skills_required"]:
        all_skills.extend(json.loads(s))
    skill_counts = Counter(all_skills)

    # Salary stats by role
    salary_stats = {}
    for role, grp in df.groupby("title"):
        salary_stats[role] = {
            "count":        int(len(grp)),
            "mean_min_lpa": round(float(grp["salary_min_lpa"].mean()), 2),
            "mean_max_lpa": round(float(grp["salary_max_lpa"].mean()), 2),
            "median_min":   round(float(grp["salary_min_lpa"].median()), 2),
            "median_max":   round(float(grp["salary_max_lpa"].median()), 2),
            "p25_min":      round(float(grp["salary_min_lpa"].quantile(0.25)), 2),
            "p75_max":      round(float(grp["salary_max_lpa"].quantile(0.75)), 2),
        }

    report = {
        "total_records":          int(len(df)),
        "date_range": {
            "min": df["posted_date"].min().date().isoformat(),
            "max": df["posted_date"].max().date().isoformat(),
        },
        "locations":              df["location"].value_counts().to_dict(),
        "title_distribution":     df["title"].value_counts().to_dict(),
        "industry_distribution":  df["industry"].value_counts().to_dict(),
        "employment_type_dist":   df["employment_type"].value_counts().to_dict(),
        "education_distribution": df["education"].value_counts().to_dict(),
        "seniority_distribution": df["seniority_band"].value_counts().to_dict(),
        "remote_allowed_pct":     round(float(df["remote_allowed"].mean()) * 100, 2),
        "salary_stats_by_role":   salary_stats,
        "skill_frequency":        dict(skill_counts.most_common(60)),
        "experience_distribution": {
            "mean_min": round(float(df["experience_min"].mean()), 2),
            "mean_max": round(float(df["experience_max"].mean()), 2),
            "median_min": float(df["experience_min"].median()),
            "median_max": float(df["experience_max"].median()),
            "band_counts": df["seniority_band"].value_counts().to_dict(),
        },
        "missing_value_analysis": df.isnull().sum().to_dict(),
        "duplicate_analysis": {
            "total_duplicates":     int(df.duplicated().sum()),
            "duplicate_job_ids":    int(df["job_id"].duplicated().sum()),
        },
        "salary_overall": {
            "min_lpa_mean":   round(float(df["salary_min_lpa"].mean()), 2),
            "max_lpa_mean":   round(float(df["salary_max_lpa"].mean()), 2),
            "min_lpa_median": round(float(df["salary_min_lpa"].median()), 2),
            "max_lpa_median": round(float(df["salary_max_lpa"].median()), 2),
            "min_lpa_std":    round(float(df["salary_min_lpa"].std()), 2),
            "max_lpa_std":    round(float(df["salary_max_lpa"].std()), 2),
        },
    }
    return report


# ---------------------------------------------------------------------------
# 16. Plots
# ---------------------------------------------------------------------------

def save_plots(df: pd.DataFrame) -> None:
    """Save EDA distribution plots."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.ticker as mticker
    except ImportError:
        print("[WARN] matplotlib not installed – skipping plots.")
        return

    print("[INFO] Saving EDA plots …")
    plt.rcParams.update({"figure.dpi": 120, "font.size": 9})

    # --- title distribution ---
    fig, ax = plt.subplots(figsize=(12, 6))
    tc = df["title"].value_counts().head(20)
    ax.barh(tc.index[::-1], tc.values[::-1], color="#4C72B0")
    ax.set_xlabel("Number of job postings")
    ax.set_title("Top 20 Job Titles – India 2023-2024\n(Source: NASSCOM proportions)")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
    plt.tight_layout()
    fig.savefig(EDA_PLOTS_DIR / "title_dist.png")
    plt.close(fig)

    # --- salary distribution ---
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].hist(df["salary_min_lpa"], bins=40, color="#55A868", edgecolor="white")
    axes[0].set_xlabel("Min Salary (LPA)")
    axes[0].set_title("Distribution of Minimum Salary")
    axes[1].hist(df["salary_max_lpa"], bins=40, color="#C44E52", edgecolor="white")
    axes[1].set_xlabel("Max Salary (LPA)")
    axes[1].set_title("Distribution of Maximum Salary")
    for ax in axes:
        ax.set_ylabel("Count")
    plt.suptitle("Salary Distributions – Indian Job Market 2023-2024\n(Source: AmbitionBox/Glassdoor 2024)")
    plt.tight_layout()
    fig.savefig(EDA_PLOTS_DIR / "salary_dist.png")
    plt.close(fig)

    # --- skill frequency ---
    all_skills = []
    for s in df["skills_required"]:
        all_skills.extend(json.loads(s))
    from collections import Counter
    sc = Counter(all_skills).most_common(25)
    labels, vals = zip(*sc)
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.barh(list(labels)[::-1], list(vals)[::-1], color="#8172B2")
    ax.set_xlabel("Frequency")
    ax.set_title("Top 25 In-Demand Skills – India 2023-2024\n(Source: Naukri/LinkedIn job posting tags)")
    plt.tight_layout()
    fig.savefig(EDA_PLOTS_DIR / "skill_freq.png")
    plt.close(fig)

    # --- location demand ---
    fig, ax = plt.subplots(figsize=(9, 5))
    lc = df["location"].value_counts()
    ax.bar(lc.index, lc.values, color="#64B5CD")
    ax.set_ylabel("Job Postings")
    ax.set_title("City-wise Demand – India 2023-2024\n(Source: Naukri JobSpeak Index 2024)")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    fig.savefig(EDA_PLOTS_DIR / "location_demand.png")
    plt.close(fig)

    # --- monthly trend ---
    df2 = df.copy()
    df2["month"] = df2["posted_date"].dt.to_period("M")
    monthly = df2.groupby("month").size().sort_index()
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(monthly.index.astype(str), monthly.values, marker="o", linewidth=2,
            color="#4C72B0", markersize=4)
    ax.fill_between(monthly.index.astype(str), monthly.values, alpha=0.2, color="#4C72B0")
    ax.set_xlabel("Month")
    ax.set_ylabel("Job Postings")
    ax.set_title("Monthly Job Posting Trend – India 2023-2024\n(Source: Naukri JobSpeak seasonal pattern)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    fig.savefig(EDA_PLOTS_DIR / "monthly_trend.png")
    plt.close(fig)

    print(f"[INFO] Plots saved to {EDA_PLOTS_DIR}")


# ---------------------------------------------------------------------------
# 17. Summary printer
# ---------------------------------------------------------------------------

def print_summary(df: pd.DataFrame, report: dict) -> None:
    sep = "=" * 68
    print(f"\n{sep}")
    print("  INDIA JOB MARKET DATASET  –  BUILD SUMMARY")
    print(sep)
    print(f"  Total records          : {report['total_records']:,}")
    print(f"  Date range             : {report['date_range']['min']} → {report['date_range']['max']}")
    print(f"  Columns                : {list(df.columns)}")
    print(f"  Duplicate rows         : {report['duplicate_analysis']['total_duplicates']}")
    print(f"  Duplicate job_ids      : {report['duplicate_analysis']['duplicate_job_ids']}")
    print(f"  Missing values         : {sum(report['missing_value_analysis'].values())}")
    print(f"  Remote-allowed jobs    : {report['remote_allowed_pct']:.1f}%")

    print(f"\n  {'─'*32}  LOCATIONS  {'─'*23}")
    for loc, cnt in sorted(report["locations"].items(), key=lambda x: -x[1]):
        pct = cnt / report["total_records"] * 100
        bar = "█" * int(pct / 1.5)
        print(f"  {loc:<14} {cnt:5,}  ({pct:5.1f}%)  {bar}")

    print(f"\n  {'─'*32}  TOP 10 TITLES  {'─'*18}")
    for title, cnt in list(report["title_distribution"].items())[:10]:
        pct = cnt / report["total_records"] * 100
        print(f"  {title:<30} {cnt:5,}  ({pct:4.1f}%)")

    print(f"\n  {'─'*32}  INDUSTRIES  {'─'*22}")
    for ind, cnt in sorted(report["industry_distribution"].items(), key=lambda x: -x[1]):
        pct = cnt / report["total_records"] * 100
        print(f"  {ind:<22} {cnt:5,}  ({pct:4.1f}%)")

    print(f"\n  {'─'*32}  SALARY OVERVIEW (LPA)  {'─'*10}")
    so = report["salary_overall"]
    print(f"  Mean min salary  : {so['min_lpa_mean']:>7.2f} LPA")
    print(f"  Mean max salary  : {so['max_lpa_mean']:>7.2f} LPA")
    print(f"  Median min salary: {so['min_lpa_median']:>7.2f} LPA")
    print(f"  Median max salary: {so['max_lpa_median']:>7.2f} LPA")

    print(f"\n  {'─'*32}  TOP 15 SKILLS  {'─'*17}")
    for skill, cnt in list(report["skill_frequency"].items())[:15]:
        pct = cnt / sum(report["skill_frequency"].values()) * 100
        print(f"  {skill:<30} {cnt:6,}  ({pct:4.1f}%)")

    print(f"\n  {'─'*32}  EXPERIENCE BANDS  {'─'*14}")
    for band, cnt in report["experience_distribution"]["band_counts"].items():
        pct = cnt / report["total_records"] * 100
        print(f"  {band:<10} {cnt:5,}  ({pct:4.1f}%)")

    print(f"\n  Output CSV  : {OUTPUT_CSV}")
    print(f"  EDA JSON    : {EDA_JSON}")
    print(f"  EDA plots   : {EDA_PLOTS_DIR}")
    print(sep)


# ---------------------------------------------------------------------------
# 18. Entry point
# ---------------------------------------------------------------------------

def main():
    print("[INFO] SkillGraph AI – India Job Dataset Builder")
    print(f"[INFO] NumPy seed={SEED}, records={N_RECORDS}")

    df = generate_dataset(N_RECORDS)

    # Save CSV
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"[INFO] CSV saved to {OUTPUT_CSV}  ({os.path.getsize(OUTPUT_CSV) / 1024:.1f} KB)")

    # EDA
    report = run_eda(df)

    # Save EDA JSON
    with open(EDA_JSON, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(f"[INFO] EDA report saved → {EDA_JSON}")

    # Plots
    save_plots(df)

    # Summary
    print_summary(df, report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
