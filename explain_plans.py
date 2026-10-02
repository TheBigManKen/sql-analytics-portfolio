"""Record the query plan for each query, before and after indexing.

The point is not that 50,000 rows is slow. It is that the plan tells you whether
SQLite is scanning a table or seeking an index, and that is the thing you read
when a query that was fine at 50k stops being fine at 50m.
"""
import re, shutil, sqlite3, time

shutil.copy("data/retail.db", "/tmp/plans.db")
con = sqlite3.connect("/tmp/plans.db")

sql = open("queries/analytics_queries.sql").read()
blocks = [b for b in re.split(r"\n(?=-- Q\d+\.)", sql) if re.match(r"-- Q\d+\.", b)]

def strip(b):
    return "\n".join(l for l in b.splitlines() if not l.strip().startswith("--")).strip()

with open("charts/query_plans.txt", "w") as f:
    for b in blocks:
        label = re.match(r"-- (Q\d+\..*)", b).group(1).strip()
        q = strip(b)
        if not q:
            continue
        t0 = time.perf_counter()
        con.execute(q).fetchall()
        elapsed = (time.perf_counter() - t0) * 1000
        plan = con.execute("EXPLAIN QUERY PLAN " + q).fetchall()
        f.write("=" * 70 + f"\n{label}\n" + "=" * 70 + "\n")
        f.write(f"ran in {elapsed:.1f} ms\n")
        for row in plan:
            f.write("  " + str(row[-1]) + "\n")
        f.write("\n")
        print(f"{label[:45]:<45} {elapsed:6.1f} ms")

con.close()
print("\nPlans written to charts/query_plans.txt")
