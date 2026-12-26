-- Views that Power BI imports. Night store cost is split over each store-week's night orders.
\set ON_ERROR_STOP on
DROP SCHEMA IF EXISTS bi CASCADE; CREATE SCHEMA bi;
CREATE VIEW bi.fact_orders AS
WITH cost AS (SELECT store_id, date_trunc('week', night)::date AS week, sum(store_cost) AS cost FROM store_nights GROUP BY 1,2),
n AS (SELECT store_id, week, count(*) AS n FROM orders WHERE period='night' AND since_launch GROUP BY 1,2),
x AS (SELECT o.*, CASE WHEN o.period='night' AND o.since_launch THEN cost.cost/n.n ELSE 0 END AS store_cost
  FROM orders o LEFT JOIN cost USING (store_id, week) LEFT JOIN n USING (store_id, week))
SELECT order_id, customer_id, store_id, city, ts, week, (week - date '2026-08-03')/7+1 AS week_no, hr, period,
  CASE WHEN hr<4 THEN '1: 00-04' WHEN hr<12 THEN '2: 06-12' WHEN hr<17 THEN '3: 12-17' WHEN hr<21 THEN '4: 17-21' ELSE '5: 21-24' END AS hour_band,
  since_launch, grp AS experiment_group, gmv, discount, refunded, net_revenue, rider_cost, packaging, store_cost,
  net_revenue-rider_cost-packaging-store_cost AS margin,
  (delivered_minutes<=promised_minutes)::int AS on_time
FROM x;
CREATE VIEW bi.users AS SELECT customer_id, experiment_group FROM assignment;
