import sqlite3
conn = sqlite3.connect('data/skillgraph.db')
cur = conn.cursor()
for t, in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    c = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t}: {c:,}")
conn.close()
