-- Run from the repo root (data/orders.csv must be unzipped first, see README):
--   psql -d zippto -f sql/postgres/01_load_clean.sql
\set ON_ERROR_STOP on
DROP SCHEMA IF EXISTS bi CASCADE;
DROP TABLE IF EXISTS raw, ist, dedup, clean, refunds, orders, store_nights, stores, assignment, rider_cost CASCADE;
CREATE TABLE raw (order_id text, customer_id text, store_id text, rider_id text, city text, created_at text,
  source_system text, status text, gmv numeric, discount numeric, delivery_fee numeric, promo_code text,
  promised_minutes int, delivered_minutes numeric, is_test boolean);
CREATE TABLE stores (store_id text PRIMARY KEY, city text, night_enabled boolean);
CREATE TABLE assignment (customer_id text PRIMARY KEY, experiment_group text, assigned_at date);
CREATE TABLE rider_cost (hour int PRIMARY KEY, rider_cost_per_order numeric);
\copy raw FROM 'data/orders.csv' WITH (FORMAT csv, HEADER)
\copy stores FROM 'data/stores.csv' WITH (FORMAT csv, HEADER)
\copy assignment FROM 'data/experiment_assignment.csv' WITH (FORMAT csv, HEADER)
\copy rider_cost FROM 'data/cost_rider_by_hour.csv' WITH (FORMAT csv, HEADER)

-- 1. UTC (ends in Z) to IST
CREATE TABLE ist AS SELECT *, CASE WHEN created_at LIKE '%Z'
    THEN replace(replace(created_at,'T',' '),'Z','')::timestamp + interval '330 minutes'
    ELSE created_at::timestamp END AS ts FROM raw;
-- 2. one row per order_id + status
CREATE TABLE dedup AS SELECT DISTINCT ON (order_id, status) * FROM ist ORDER BY order_id, status, source_system;
-- 3. drop test orders; 4. city from the store master
CREATE TABLE clean AS SELECT d.order_id, d.customer_id, d.store_id, d.status, d.gmv, d.discount, d.delivery_fee,
  d.promised_minutes, d.delivered_minutes, d.ts, s.city FROM dedup d JOIN stores s USING (store_id) WHERE NOT d.is_test;
-- 5. refunds belong to the original order
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refunded FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE orders AS SELECT c.order_id, c.customer_id, c.store_id, c.city, c.ts, c.gmv, c.discount, c.delivery_fee,
  c.promised_minutes, c.delivered_minutes, coalesce(r.refunded,0) AS refunded, a.experiment_group AS grp,
  extract(hour FROM c.ts)::int AS hr,
  CASE WHEN extract(hour FROM c.ts) < 4 THEN 'night' ELSE 'day' END AS period,
  c.ts >= timestamp '2026-09-28' AS since_launch,
  date_trunc('week', c.ts)::date AS week,
  0.22*(c.gmv-c.discount)+c.delivery_fee AS net_revenue,
  k.rider_cost_per_order AS rider_cost, 7.0 AS packaging
  FROM clean c LEFT JOIN refunds r USING (order_id) LEFT JOIN assignment a USING (customer_id)
  LEFT JOIN rider_cost k ON k.hour = extract(hour FROM c.ts)::int
  WHERE c.status = 'DELIVERED';
-- all night stores x all nights since launch
CREATE TABLE store_nights AS SELECT s.store_id, s.city, n.d::date AS night, 2300.0 AS store_cost
  FROM stores s CROSS JOIN generate_series(timestamp '2026-09-28', timestamp '2026-11-22', interval '1 day') n(d)
  WHERE s.night_enabled;
