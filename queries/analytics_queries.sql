-- ============================================================
-- SQL Analytics Portfolio  |  retail.db (SQLite)
-- A set of business questions answered with analytical SQL:
-- joins, aggregation, window functions, CTEs, cohort logic.
-- Revenue uses order_items.unit_price (the price at time of sale), not the
-- product's current list price, so historical figures do not move when a price changes.
-- ============================================================

-- Q1. Top 10 products by total revenue and gross profit
SELECT p.name, p.category,
       ROUND(SUM(oi.quantity * oi.unit_price), 2)                       AS revenue,
       ROUND(SUM(oi.quantity * (oi.unit_price - oi.unit_cost)), 2)       AS gross_profit
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
-- Group by every selected non-aggregate column. SQLite tolerates bare columns
-- here; Postgres and MySQL under ONLY_FULL_GROUP_BY reject them.
GROUP BY p.product_id, p.name, p.category
ORDER BY revenue DESC
LIMIT 10;

-- Q2. Monthly revenue with month-over-month growth (window function)
WITH monthly AS (
  SELECT strftime('%Y-%m', o.order_date) AS month,
         SUM(oi.quantity * oi.unit_price)  AS revenue
  FROM orders o
  JOIN order_items oi ON oi.order_id = o.order_id
  JOIN products p     ON p.product_id = oi.product_id
  GROUP BY month
)
SELECT month,
       ROUND(revenue, 2) AS revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- Q3. Revenue by customer segment and channel (pivot-style)
SELECT c.segment,
       ROUND(COALESCE(SUM(CASE WHEN o.channel='Web'    THEN oi.quantity*oi.unit_price END), 0),0) AS web,
       ROUND(COALESCE(SUM(CASE WHEN o.channel='Mobile' THEN oi.quantity*oi.unit_price END), 0),0) AS mobile,
       ROUND(COALESCE(SUM(CASE WHEN o.channel='Store'  THEN oi.quantity*oi.unit_price END), 0),0) AS store,
       ROUND(COALESCE(SUM(CASE WHEN o.channel='Partner'THEN oi.quantity*oi.unit_price END), 0),0) AS partner,
       ROUND(SUM(oi.quantity*oi.unit_price),0) AS total
FROM customers c
JOIN orders o      ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
GROUP BY c.segment
ORDER BY total DESC;

-- Q4. Top 5 customers per country by lifetime spend (RANK window + CTE)
WITH cust_spend AS (
  SELECT c.customer_id, c.name, c.country,
         SUM(oi.quantity * oi.unit_price) AS lifetime_spend
  FROM customers c
  JOIN orders o       ON o.customer_id = c.customer_id
  JOIN order_items oi ON oi.order_id = o.order_id
  JOIN products p     ON p.product_id = oi.product_id
  GROUP BY c.customer_id, c.name, c.country
), ranked AS (
  SELECT *, RANK() OVER (PARTITION BY country ORDER BY lifetime_spend DESC) AS rnk
  FROM cust_spend
)
SELECT country, name, ROUND(lifetime_spend, 2) AS lifetime_spend, rnk
FROM ranked WHERE rnk <= 5
ORDER BY country, rnk;

-- Q5. Average order value (AOV) and orders-per-customer by segment
SELECT c.segment,
       COUNT(DISTINCT o.order_id)                                   AS orders,
       COUNT(DISTINCT c.customer_id)                                AS customers,
       ROUND(1.0*COUNT(DISTINCT o.order_id)/COUNT(DISTINCT c.customer_id),2) AS orders_per_customer,
       ROUND(SUM(oi.quantity*oi.unit_price)/COUNT(DISTINCT o.order_id),2)     AS aov
FROM customers c
JOIN orders o       ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
GROUP BY c.segment;

-- Q6. New vs returning customers per month (first-order cohort logic)
WITH first_order AS (
  SELECT customer_id, MIN(order_date) AS first_date
  FROM orders GROUP BY customer_id
)
SELECT strftime('%Y-%m', o.order_date) AS month,
       COUNT(DISTINCT CASE WHEN strftime('%Y-%m', o.order_date) = strftime('%Y-%m', f.first_date)
                           THEN o.customer_id END)               AS new_customers,
       COUNT(DISTINCT CASE WHEN strftime('%Y-%m', o.order_date) > strftime('%Y-%m', f.first_date)
                           THEN o.customer_id END)               AS returning_customers,
       COUNT(DISTINCT o.customer_id)                             AS active_customers,
       ROUND(100.0 * COUNT(DISTINCT CASE WHEN strftime('%Y-%m', o.order_date) > strftime('%Y-%m', f.first_date)
                           THEN o.customer_id END) / COUNT(DISTINCT o.customer_id), 1) AS pct_returning
FROM orders o
JOIN first_order f ON f.customer_id = o.customer_id
GROUP BY month ORDER BY month;

-- Q7. Category revenue contribution (% of total via subquery)
SELECT p.category,
       ROUND(SUM(oi.quantity*oi.unit_price),0) AS revenue,
       ROUND(100.0*SUM(oi.quantity*oi.unit_price) /
             (SELECT SUM(oi2.quantity*oi2.unit_price)
              FROM order_items oi2),1) AS pct_of_total
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category ORDER BY revenue DESC;
