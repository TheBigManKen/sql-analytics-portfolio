# SQL Analytics Portfolio

A set of business questions answered with analytical SQL on a small retail database I built
from scratch. It covers joins, aggregation, window functions, CTEs, and cohort logic.

Stack: SQL (SQLite), Python for the data build and query runner

## The database
`build_db.py` creates a retail database with four related tables:

- `customers` (2,000 rows): id, name, country, signup date, segment
- `products` (60 rows): id, name, category, unit price, unit cost
- `orders` (20,000 rows): id, customer, order date, channel
- `order_items` (~50,000 rows): order, product, quantity, and the unit price and
  cost **at the time of sale**

That last part matters. If revenue is computed from `products.unit_price`, it uses
today's list price, so changing a price silently rewrites every historical order.
The sale price is stored on the line item instead. `(order_id, product_id)` is a
composite primary key, so one order cannot contain the same product twice.

Everything is synthetic and reproducible with a fixed seed.

## Run it
```bash
pip install -r requirements.txt
python build_db.py        # builds data/retail.db
python run_queries.py     # runs every query, prints results, saves a chart
```

## The queries
All seven live in `queries/analytics_queries.sql`:

1. Top 10 products by revenue and gross profit
2. Monthly revenue with month over month growth, using a window function
3. Revenue by customer segment and channel, pivoted with CASE
4. Top 5 customers per country by lifetime spend, using RANK and CTEs
5. Average order value and orders per customer by segment
6. New vs returning customers per month, using first order cohort logic
7. Category revenue contribution as a percent of total, using a subquery

## A few things the data showed
Electronics drives 45.4% of total revenue, more than the next two categories combined.

Average order value sits around $467 to $472 across all three customer segments, so segments
differ in volume more than in basket size.

New customer acquisition is front loaded. The first month brings in 705 new customers, and it
tapers off month over month after that.

## Chart
![](charts/category_revenue.png)

## Query plans

`explain_plans.py` writes `EXPLAIN QUERY PLAN` and a timing for every query to
`charts/query_plans.txt`. At 50,000 line items nothing here is slow; the reason to
look is that the plan tells you whether SQLite is scanning a table or seeking an
index, and that is what you read when a query that was fine at 50k stops being fine
at 50m.

## What this cannot tell you

The data is synthetic and generated from a fixed seed, so every pattern in it is one
I put there. It can show that the SQL is correct and that the plans are sensible. It
cannot tell you anything about a real retail business, and none of the findings here
should be read as insight into one. With real data the first questions would be about
refunds, cancelled orders and partial shipments, none of which this schema models.
