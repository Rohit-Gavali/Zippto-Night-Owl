# Answers to the 12 questions

## Q1 Delivered orders after cleaning
```sql
SELECT count(*) AS delivered_orders FROM orders;
```
```
 delivered_orders
           316981
```

## Q2 Net GMV by city since launch
```sql
SELECT city, round(sum(gmv)-sum(refunded),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
```
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

## Q3 Night share of orders since launch
```sql
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
```
```
 night_share_pct
           16.89
```

## Q4 AOV night vs day since launch
```sql
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period ORDER BY period DESC;
```
```
period    aov
 night 475.08
   day 575.30
```

## Q5 On-time % night vs day
```sql
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period ORDER BY period DESC;
```
```
period  on_time_pct
 night        80.31
   day        66.58
```

## Q6 Contribution margin per order, night vs day
```sql
WITH o AS (SELECT period, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch GROUP BY period),
s AS (SELECT sum(store_cost) c FROM store_nights)
SELECT period, round((v - CASE WHEN period='night' THEN c ELSE 0 END)/n,2) AS cm_per_order FROM o, s ORDER BY period DESC;
```
```
period  cm_per_order
 night        -21.52
   day         97.17
```

## Q7 Night contribution margin per order by city (worst first)
```sql
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) v FROM orders WHERE since_launch AND period='night' GROUP BY city),
s AS (SELECT city, sum(store_cost) c FROM store_nights GROUP BY city)
SELECT city, round((v-c)/n,2) AS night_cm_per_order FROM o JOIN s USING (city) ORDER BY 2;
```
```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```

## Q8 Night repeat rate
```sql
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
```
```
 night_repeat_pct
            85.72
```

## Q9 Refund rate night vs day
```sql
SELECT period, round(100.0*sum(refunded)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period ORDER BY period DESC;
```
```
period  refund_rate_pct
 night            2.719
   day            1.810
```

## Q10 Duplicate order rows removed
```sql
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicate_rows;
```
```
 duplicate_rows
           3702
```

## Q11 Raw rows stamped in UTC
```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
```
```
 utc_rows
   102224
```

## Q12 Night orders per assigned user by experiment group
```sql
WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv', header=true) GROUP BY 1),
o AS (SELECT grp, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1),
r AS (SELECT grp, users, n, n*1.0/users AS per_user FROM a JOIN o USING (grp))
SELECT grp, users, n AS night_orders, round(per_user,4) AS per_user,
  round(100*(per_user/(SELECT per_user FROM r WHERE grp='control')-1),2) AS lift_pct FROM r ORDER BY grp DESC;
```
```
          grp  users  night_orders  per_user  lift_pct
free_delivery  21098         15754    0.7467     14.85
      control  20902         13589    0.6501      0.00
```