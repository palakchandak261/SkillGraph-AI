import sqlite3
conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()

# Check UI/UX occupation
rows = cur.execute("SELECT id, title, aliases_json FROM occupations WHERE lower(title) LIKE '%ui%' OR lower(title) LIKE '%ux%' OR lower(title) LIKE '%designer%'").fetchall()
for r in rows: print(r)

print("\nAll India occupations:")
rows = cur.execute("SELECT id, title, onet_code, taxonomy_source FROM occupations WHERE taxonomy_source='india_pipeline' ORDER BY title").fetchall()
for r in rows: print(f"  id={r[0]} title='{r[1]}' onet={r[2]}")

conn.close()
