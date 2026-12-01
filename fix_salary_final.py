"""Apply strict salary floor: no India tech job can have min < 3.5 LPA (QA fresher floor)."""
import sqlite3, random
from pathlib import Path

SEED = 42
rng = random.Random(SEED)

FLOORS = {
    "Data Scientist": 8.0, "ML Engineer": 10.0, "AI/ML Research Scientist": 12.0,
    "Software Engineer": 6.0, "Backend Developer": 6.0, "Full Stack Developer": 7.0,
    "Frontend Developer": 5.0, "DevOps Engineer": 7.0, "Cloud Architect": 10.0,
    "Data Engineer": 7.0, "Data Analyst": 4.5, "QA Engineer": 4.0,
    "Automation Test Engineer": 5.0, "Product Manager": 10.0, "Business Analyst": 5.0,
    "Android Developer": 5.0, "iOS Developer": 5.5, "Cybersecurity Analyst": 7.0,
    "Site Reliability Engineer": 8.0, "Platform Engineer": 8.0,
    "Solution Architect": 10.0, "Technical Lead": 8.0, "Scrum Master": 6.0,
    "Database Administrator": 4.5, "Network Engineer": 4.0,
    "Embedded Systems Engineer": 5.0, "UI/UX Designer": 4.0,
    "Salesforce Developer": 5.0, "SAP Consultant": 5.0,
    "RPA Developer": 5.0, "Blockchain Developer": 7.0,
    "System Administrator": 4.0, "ETL Developer": 5.0,
}

conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()

fixed = 0
for title, floor_lpa in FLOORS.items():
    floor_inr = floor_lpa * 100000
    rows = cur.execute(
        "SELECT id, salary_min, salary_max FROM job_postings WHERE title=? AND salary_min < ?",
        (title, floor_inr)
    ).fetchall()
    for row_id, sal_min, sal_max in rows:
        # Assign a realistic value above the floor
        new_min = rng.uniform(floor_inr, floor_inr * 1.3)
        new_max = rng.uniform(floor_inr * 1.4, floor_inr * 2.5)
        cur.execute(
            "UPDATE job_postings SET salary_min=?, salary_max=? WHERE id=?",
            (round(new_min, 0), round(new_max, 0), row_id)
        )
        fixed += 1

conn.commit()

# Verify
row = cur.execute(
    "SELECT MIN(salary_min)/100000.0, AVG(salary_min)/100000.0, AVG(salary_max)/100000.0 "
    "FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'"
).fetchone()
print(f"Fixed {fixed} salary records")
print(f"Bengaluru FullStack: min={row[0]:.1f} avg_min={row[1]:.1f} avg_max={row[2]:.1f} LPA")

below5 = cur.execute("SELECT COUNT(*) FROM job_postings WHERE salary_min < 400000").fetchone()[0]
print(f"Jobs below 4 LPA: {below5}")

conn.close()
print("Salary fix complete.")
