-- Q1 Delivered orders after cleaning
SELECT count(*) AS delivered_orders FROM orders;
-- Q2 Net GMV by city since launch
SELECT city, round(sum(gmv)-sum(refunded),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3 Night share of orders since launch
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4 AOV night vs day since launch
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period ORDER BY period DESC;
-- Q5 On-time % night vs day
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period ORDER BY period DESC;
-- Q6 Contribution margin per order, night vs day
WITH o AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch GROUP BY period),
s AS (SELECT sum(store_cost) c FROM store_nights)
SELECT period, round((v - CASE WHEN period='night' THEN c ELSE 0 END)/n,2) AS cm_per_order FROM o, s ORDER BY period DESC;
-- Q7 Night contribution margin per order by city (worst first)
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch AND period='night' GROUP BY city),
s AS (SELECT city, sum(store_cost) c FROM store_nights GROUP BY city)
SELECT city, round((v-c)/n,2) AS night_cm_per_order FROM o JOIN s USING (city) ORDER BY 2;
-- Q8 Night repeat rate
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
-- Q9 Refund rate night vs day
SELECT period, round(100.0*sum(refunded)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period ORDER BY period DESC;
-- Q10 Duplicate order rows removed
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicate_rows;
-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user by experiment group
WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv', header=true) GROUP BY 1),
o AS (SELECT grp, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1),
r AS (SELECT grp, users, n, n*1.0/users AS per_user FROM a JOIN o USING (grp))
SELECT grp, users, n AS night_orders, round(per_user,4) AS per_user,
  round(100*(per_user/(SELECT per_user FROM r WHERE grp='control')-1),2) AS lift_pct FROM r ORDER BY grp DESC;
