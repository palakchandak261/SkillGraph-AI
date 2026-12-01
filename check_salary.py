import sqlite3
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()

row = cur.execute(
    "SELECT MIN(salary_min)/100000.0, AVG(salary_min)/100000.0, AVG(salary_max)/100000.0 "
    "FROM job_postings WHERE title='Full Stack Developer' AND location='Bengaluru'"
).fetchone()
print(f"Bengaluru FullStack: min={row[0]:.1f} avg_min={row[1]:.1f} avg_max={row[2]:.1f} LPA")

row2 = cur.execute(
    "SELECT MIN(salary_min)/100000.0, AVG(salary_min)/100000.0 "
    "FROM job_postings WHERE salary_min < 700000 AND title='Full Stack Developer'"
).fetchone()
print(f"FullStack below 7 LPA: min={row2[0]:.1f} avg={row2[1]:.1f} LPA")

below_floor = cur.execute(
    "SELECT COUNT(*) FROM job_postings WHERE salary_min < 500000"
).fetchone()[0]
print(f"Jobs with salary_min < 5 LPA: {below_floor}")

conn.close()
