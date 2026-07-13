"""Run each query in queries/analytics_queries.sql and print results + a chart."""
import sqlite3, re, pandas as pd, shutil
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

# Read from a local copy (mounted fs lacks sqlite file locking).
shutil.copy("data/retail.db", "/tmp/retail_read.db")
con = sqlite3.connect("/tmp/retail_read.db")
sql = open("queries/analytics_queries.sql").read()
# split into labelled queries by the "-- Qn." comments
blocks = re.split(r"\n(?=-- Q\d+\.)", sql)
results = {}
for b in blocks:
    m = re.match(r"-- (Q\d+\..*)", b)
    if not m:
        continue
    label = m.group(1).strip()
    query = "\n".join(l for l in b.splitlines() if not l.strip().startswith("--"))
    if not query.strip():
        continue
    df = pd.read_sql_query(query, con)
    results[label] = df
    print("\n" + "="*70 + f"\n{label}\n" + "="*70)
    print(df.head(10).to_string(index=False))

# Chart: category revenue contribution (Q7)
q7 = [v for k,v in results.items() if k.startswith("Q7")][0]
plt.rcParams.update({"figure.dpi":120,"axes.spines.top":False,"axes.spines.right":False})
fig, ax = plt.subplots(figsize=(7,4))
ax.bar(q7.category, q7.revenue/1e3, color="#2b6cb0")
for i,(r,pc) in enumerate(zip(q7.revenue/1e3, q7.pct_of_total)):
    ax.text(i, r, f"{pc}%", ha="center", va="bottom", fontsize=9)
ax.set_title("Revenue contribution by category"); ax.set_ylabel("Revenue ($K)")
ax.grid(alpha=0.25)
fig.tight_layout(); fig.savefig("charts/category_revenue.png"); plt.close()

with open("charts/query_results.txt","w") as f:
    for k,v in results.items():
        f.write("="*70 + f"\n{k}\n" + "="*70 + "\n")
        f.write(v.head(10).to_string(index=False) + "\n\n")
con.close()
print("\nSaved results to charts/query_results.txt and charts/category_revenue.png")
