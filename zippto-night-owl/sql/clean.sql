-- 1. timestamps to IST (legacy_pos rows end in 'Z' = UTC)
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv.gz', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE ist AS SELECT * EXCLUDE (city),
  CASE WHEN created_at LIKE '%Z' THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP) + INTERVAL 330 MINUTE
       ELSE CAST(created_at AS TIMESTAMP) END AS ts FROM raw;
-- 2. duplicates: one row per order_id + status (app and POS copies share the IST time)
CREATE OR REPLACE TABLE dedup AS SELECT * FROM ist
  QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system) = 1;
-- 3. test orders out; 4. city taken from the store master (fixes all spellings)
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/stores.csv', header=true);
CREATE OR REPLACE TABLE clean AS SELECT d.*, s.city FROM dedup d JOIN stores s USING (store_id) WHERE NOT is_test;
-- 5. refunds: negative rows, attributed to the ORIGINAL order's time
CREATE OR REPLACE TABLE refunds AS SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refunded FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE OR REPLACE TABLE orders AS SELECT c.order_id, c.customer_id, c.store_id, c.city, c.ts, c.gmv, c.discount, c.delivery_fee,
  c.promised_minutes, c.delivered_minutes, coalesce(r.refunded,0) AS refunded, e.experiment_group AS grp,
  hour(c.ts) AS hr,
  CASE WHEN hour(c.ts)<4 THEN 'night' ELSE 'day' END AS period,
  c.ts >= TIMESTAMP '2026-09-28' AS since_launch,
  CAST(date_trunc('week', c.ts) AS DATE) AS week,
  0.22*(c.gmv-c.discount)+c.delivery_fee AS net_revenue,
  k.rider_cost_per_order AS rider_cost, 7.0::DOUBLE AS packaging
  FROM clean c LEFT JOIN refunds r USING (order_id)
  LEFT JOIN read_csv('data/experiment_assignment.csv', header=true) e USING (customer_id)
  LEFT JOIN read_csv('data/cost_rider_by_hour.csv', header=true) k ON k.hour=hour(c.ts)
  WHERE c.status='DELIVERED';
-- every night-enabled store x every night since launch, including empty ones
CREATE OR REPLACE TABLE store_nights AS SELECT s.store_id, s.city, CAST(n.d AS DATE) AS night, 2300.0::DOUBLE AS store_cost
  FROM stores s, generate_series(TIMESTAMP '2026-09-28', TIMESTAMP '2026-11-22', INTERVAL 1 DAY) n(d) WHERE s.night_enabled;
