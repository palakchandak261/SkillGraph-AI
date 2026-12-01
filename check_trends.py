import sqlite3, numpy as np
from collections import defaultdict

conn = sqlite3.connect("data/skillgraph.db")
cur = conn.cursor()
rows = cur.execute("SELECT skill_id, demand_share FROM skill_demand_observations ORDER BY skill_id, period_start").fetchall()
conn.close()

series = defaultdict(list)
for sk_id, share in rows:
    series[sk_id].append(float(share))

growths = []
for sk_id, shares in series.items():
    if len(shares) < 5: continue
    y = np.array(shares)
    mean_y = y.mean()
    if mean_y < 1e-6: continue
    slope = np.polyfit(np.arange(len(y)), y, 1)[0]
    ann = slope * 12 / mean_y * 100
    growths.append(ann)

growths_sorted = sorted(growths)
neg = sum(1 for g in growths if g < 0)
pos = sum(1 for g in growths if g > 0)
zero = sum(1 for g in growths if g == 0)

print(f"Total skills with series: {len(growths)}")
print(f"Negative growth: {neg} ({round(neg/len(growths)*100,1)}%)")
print(f"Positive growth: {pos} ({round(pos/len(growths)*100,1)}%)")
print(f"Min: {min(growths):.1f}  Max: {max(growths):.1f}  Mean: {np.mean(growths):.1f}")
print(f"P10: {np.percentile(growths,10):.1f}  P33: {np.percentile(growths,33):.1f}  P67: {np.percentile(growths,67):.1f}  P90: {np.percentile(growths,90):.1f}")
print(f"Bottom 10: {growths_sorted[:5]}")
print(f"Top 10: {growths_sorted[-5:]}")
