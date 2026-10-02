"""
Build a small relational retail database (SQLite) for the SQL analytics portfolio.
Schema: customers, products, orders, order_items.
"""
import sqlite3, numpy as np, pandas as pd, shutil, os

rng = np.random.default_rng(3)
# SQLite needs a fs with file locking; build in local tmp then copy to data/.
TMP_DB = "/tmp/retail.db"
if os.path.exists(TMP_DB):
    os.remove(TMP_DB)
con = sqlite3.connect(TMP_DB)
cur = con.cursor()
cur.executescript("""
DROP TABLE IF EXISTS order_items; DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;    DROP TABLE IF EXISTS customers;
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, country TEXT, signup_date TEXT, segment TEXT);
CREATE TABLE products  (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, unit_price REAL, unit_cost REAL);
CREATE TABLE orders    (order_id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, channel TEXT,
                        FOREIGN KEY(customer_id) REFERENCES customers(customer_id));
-- Composite primary key: without it the generator could emit the same product
-- twice in one order as two rows, which silently breaks any count of distinct
-- products per order and any downstream dedupe assumption.
-- unit_price / unit_cost are snapshotted at the time of sale. Without them,
-- revenue has to be computed from products.unit_price, which is the CURRENT
-- price: change a price and every historical order silently re-prices itself.
CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, quantity INTEGER,
                        unit_price REAL, unit_cost REAL,
                        PRIMARY KEY (order_id, product_id),
                        FOREIGN KEY(order_id) REFERENCES orders(order_id),
                        FOREIGN KEY(product_id) REFERENCES products(product_id));
""")

# Customers
countries = ["Canada","USA","UK","Germany","Australia","France"]
segments = ["Consumer","Small Business","Enterprise"]
n_cust = 2000
cust = []
for i in range(1, n_cust+1):
    sd = (pd.Timestamp("2022-01-01") + pd.Timedelta(days=int(rng.integers(0, 1000)))).date().isoformat()
    cust.append((i, f"Customer {i}", rng.choice(countries, p=[.4,.25,.12,.1,.08,.05]),
                 sd, rng.choice(segments, p=[.6,.28,.12])))
cur.executemany("INSERT INTO customers VALUES (?,?,?,?,?)", cust)

# Products
cats = {"Electronics":(50,400),"Home":(15,120),"Office":(5,80),"Apparel":(10,90),"Sports":(12,150)}
prod = []; pid = 1
for c,(lo,hi) in cats.items():
    for _ in range(12):
        price = round(float(rng.uniform(lo,hi)),2)
        prod.append((pid, f"{c} Item {pid}", c, price, round(price*float(rng.uniform(.5,.75)),2)))
        pid += 1
cur.executemany("INSERT INTO products VALUES (?,?,?,?,?)", prod)
price_by_pid = {r[0]: (r[3], r[4]) for r in prod}
n_prod = pid-1

# Orders + items
channels = ["Web","Mobile","Store","Partner"]
oid = 1; orders=[]; items=[]
for _ in range(20000):
    cid = int(rng.integers(1, n_cust+1))
    od = (pd.Timestamp("2023-01-01") + pd.Timedelta(days=int(rng.integers(0, 730)))).date().isoformat()
    orders.append((oid, cid, od, rng.choice(channels, p=[.45,.3,.15,.1])))
    # Draw distinct products so one order never contains the same product twice.
    k = int(rng.integers(1, 5))
    for pid_sel in rng.choice(np.arange(1, n_prod + 1), size=k, replace=False):
        base_price, base_cost = price_by_pid[int(pid_sel)]
        # Prices drift over time, so the sale price is not today's list price.
        drift = float(rng.normal(1.0, 0.04))
        items.append((oid, int(pid_sel), int(rng.integers(1, 4)),
                      round(base_price * drift, 2), round(base_cost * drift, 2)))
    oid += 1
cur.executemany("INSERT INTO orders VALUES (?,?,?,?)", orders)
cur.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", items)
# Indexes on the join keys. 50k line items joined three ways is small, but the
# point of a SQL portfolio is to show the plan changing, not just the result.
cur.executescript("""
CREATE INDEX idx_orders_customer   ON orders(customer_id);
CREATE INDEX idx_orders_date       ON orders(order_date);
CREATE INDEX idx_items_product     ON order_items(product_id);
CREATE INDEX idx_products_category ON products(category);
""")
cur.execute("ANALYZE")
con.commit()
con.close()
shutil.copy(TMP_DB, "data/retail.db")
print(f"customers={n_cust} products={n_prod} orders={len(orders)} order_items={len(items)}")
print("Copied database to data/retail.db")
