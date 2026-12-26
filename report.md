# Zippto Night Owl report

## CFO memo

**To:** CFO  **Subject:** Night delivery (midnight–4 AM)

**Decision:** End free night delivery now. Do not keep night delivery in its current form. Run a time-boxed 8-week fix in Bengaluru and Mumbai, and pause nights in Gurugram and Hyderabad.

**Evidence**

1. Night orders lose money: −₹24 contribution per order against +₹95 by day. All four cities are negative: Hyderabad −₹55, Gurugram −₹53, Mumbai −₹12, Bengaluru −₹5. Night store cost (about ₹70 per order) is the main cause.
2. Free delivery buys orders at a loss: night orders per user rose 14.9% (95% CI about 10–19%), but night margin per user fell 33% and total margin per user fell 2.1% (p = 0.014).
3. The habit is not showing: the free-delivery lift fell from 37% in the launch week to about 0% in week 16.

**Conditions for the 8-week fix:** charge the night fee, test fewer night stores per city, and close nights in a city that is not margin-positive at the end. Break-even is about 50 orders per store per night; today the average is about 33.

**Risks**

- Night users repeat often (86% ordered twice or more); closing nights may lose some customers.
- Store consolidation assumes orders move to the remaining stores. This is untested.
- Only 8 weeks of night data; demand or store costs may change.


## M1 Data quality

| issue | rows_affected | fix | rows_before | rows_after |
|---|---|---|---|---|
| UTC timestamps (legacy_pos) mixed with IST | 102224 | Added 5h30m to Z-stamped rows | 340249 | 340249 |
| City spelling variants | 102359 | Mapped to 4 city names | 340249 | 340249 |
| Test orders | 917 | Removed (is_test or C_TEST customer) | 340249 | 339332 |
| Duplicate order rows | 3685 | Kept one row per order_id + status | 339332 | 335647 |
| Refunds as negative rows | 10005 | Moved to a refund column on the original order | 335647 | 325642 |
| Cancelled orders | 8661 | Excluded (delivered only) | 325642 | 316981 |

Duplicate copies agreed on time (after IST conversion), GMV, discount, customer and store. No refund lacked a delivered order.

## M2 Unit economics (since launch, ₹ per order)

| band | city | orders | gmv | net_revenue | rider | packaging | cm_before_store | store | cm_per_order |
|---|---|---|---|---|---|---|---|---|---|
| day | Bengaluru | 48679.0 | 574.42 | 136.49 | 34.81 | 7.0 | 94.67 | 0.0 | 94.67 |
| day | Gurugram | 25770.0 | 577.5 | 137.16 | 34.81 | 7.0 | 95.35 | 0.0 | 95.35 |
| day | Hyderabad | 25581.0 | 575.15 | 136.71 | 34.8 | 7.0 | 94.91 | 0.0 | 94.91 |
| day | Mumbai | 44353.0 | 575.08 | 136.65 | 34.82 | 7.0 | 94.83 | 0.0 | 94.83 |
| night | Bengaluru | 10070.0 | 477.32 | 111.47 | 58.0 | 7.0 | 46.47 | 51.16 | -4.69 |
| night | Gurugram | 5239.0 | 471.39 | 109.85 | 58.0 | 7.0 | 44.85 | 98.34 | -53.49 |
| night | Hyderabad | 5061.0 | 478.21 | 112.12 | 58.0 | 7.0 | 47.12 | 101.8 | -54.67 |
| night | Mumbai | 8973.0 | 472.94 | 110.08 | 58.0 | 7.0 | 45.08 | 57.42 | -12.34 |

Assumptions: net revenue = 22% × (GMV − discount − refund) + delivery fee. Night store cost = ₹2,300 × 16 stores × 56 nights. If the full refunded amount is lost instead, night margin moves from about −₹24 to −₹34, so the conclusion holds.

## M3 The 12 questions

### Q1

| delivered_orders |
|---|
| 316981 |

```sql
SELECT COUNT(*) AS delivered_orders FROM orders;
```

### Q2

| city | net_gmv |
|---|---|
| Bengaluru | 32123772.0 |
| Mumbai | 29164027.0 |
| Gurugram | 17017373.0 |
| Hyderabad | 16815853.0 |

```sql
SELECT city, ROUND(SUM(gmv-refund)) AS net_gmv FROM orders WHERE since_launch=1 GROUP BY city ORDER BY net_gmv DESC;
```

### Q3

| night_share_pct |
|---|
| 16.89 |

```sql
SELECT ROUND(100.0*SUM(band='night')/COUNT(*),2) AS night_share_pct FROM orders WHERE since_launch=1;
```

### Q4

| band | aov |
|---|---|
| day | 575.3 |
| night | 475.08 |

```sql
SELECT band, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch=1 GROUP BY band;
```

### Q5

| band | on_time_pct |
|---|---|
| day | 66.58 |
| night | 80.31 |

```sql
SELECT band, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch=1 GROUP BY band;
```

### Q6

| band | cm_per_order |
|---|---|
| day | 94.88 |
| night | -24.36 |

```sql
WITH m AS (SELECT band, COUNT(*) n, SUM(0.22*(gmv-discount-refund)+delivery_fee-rider_cost_per_order-7) c
 FROM orders WHERE since_launch=1 GROUP BY band),
s AS (SELECT 2300.0 * (SELECT COUNT(*) FROM stores WHERE night_enabled=1)
 * (SELECT CAST(julianday(MAX(night_date))-julianday('2026-09-28')+1 AS INT) FROM orders) AS cost)
SELECT band, ROUND((c - CASE band WHEN 'night' THEN s.cost ELSE 0 END)/n,2) AS cm_per_order FROM m, s;
```

### Q7

| city | cm_per_night_order |
|---|---|
| Hyderabad | -54.67 |
| Gurugram | -53.49 |
| Mumbai | -12.34 |
| Bengaluru | -4.69 |

```sql
WITH m AS (SELECT city, COUNT(*) n, SUM(0.22*(gmv-discount-refund)+delivery_fee-rider_cost_per_order-7) c
 FROM orders WHERE since_launch=1 AND band='night' GROUP BY city),
s AS (SELECT city, COUNT(*)*2300.0*(SELECT CAST(julianday(MAX(night_date))-julianday('2026-09-28')+1 AS INT) FROM orders) cost
 FROM stores WHERE night_enabled=1 GROUP BY city)
SELECT city, ROUND((c-cost)/n,2) AS cm_per_night_order FROM m JOIN s USING(city) ORDER BY cm_per_night_order;
```

### Q8

| night_repeat_pct |
|---|
| 85.72 |

```sql
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS night_repeat_pct FROM
 (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch=1 AND band='night' GROUP BY customer_id);
```

### Q9

| band | refund_rate_pct |
|---|---|
| day | 1.81 |
| night | 2.719 |

```sql
SELECT band, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch=1 GROUP BY band;
```

### Q12

| experiment_group | users | night_orders | per_user |
|---|---|---|---|
| control | 20902 | 13589 | 0.6501 |
| free_delivery | 21098 | 15754 | 0.7467 |

```sql
SELECT e.experiment_group, COUNT(DISTINCT e.customer_id) AS users, COUNT(o.order_id) AS night_orders,
 ROUND(1.0*COUNT(o.order_id)/COUNT(DISTINCT e.customer_id),4) AS per_user
FROM experiment e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.band='night' AND o.since_launch=1
GROUP BY e.experiment_group;
```

### Q10

3,685 duplicate rows, counted after removing test orders.

```python
o.duplicated(['order_id','status']).sum()
```

### Q11

102,224 raw rows (all legacy_pos).

```python
raw.created_at.str.endswith('Z').sum()
```

## M4 Experiment (per assigned user, since launch)

| metric | free | control | diff | lo | hi | lift_pct | p |
|---|---|---|---|---|---|---|---|
| pre_orders | 3.4076 | 3.4141 | -0.0065 | -0.0648 | 0.0517 | -0.1918 | 0.8257 |
| converted | 0.2153 | 0.2118 | 0.0035 | -0.0043 | 0.0114 | 1.6675 | 0.3773 |
| night_orders | 0.7467 | 0.6501 | 0.0966 | 0.067 | 0.1262 | 14.855 | 0.0 |
| day_orders | 3.4539 | 3.4213 | 0.0326 | -0.026 | 0.0912 | 0.9537 | 0.2752 |
| all_orders | 4.2006 | 4.0714 | 0.1292 | 0.0635 | 0.1949 | 3.1735 | 0.0001 |
| night_margin | 25.7081 | 38.4422 | -12.7341 | -14.3469 | -11.1214 | -33.1254 | 0.0 |
| margin | 354.3653 | 362.118 | -7.7527 | -13.9341 | -1.5713 | -2.1409 | 0.014 |
| night_AOV | 475.5359 | 474.5427 | 0.9932 | -4.207 | 6.1935 | 0.2093 | 0.7081 |

- Randomisation: 21,098 vs 20,902 users (p = 0.34); pre-launch orders per user match (p = 0.83); city mix is similar.
- 95% confidence intervals use normal approximation on per-user values; AOV uses the delta method. p = 0 means below 0.00005.
- Margin here excludes the fixed night store cost.

Night orders per user by week (novelty check):

| week | free | control | lift_pct | lo | hi | p |
|---|---|---|---|---|---|---|
| 9 | 0.1084 | 0.0794 | 36.5735 | 0.0222 | 0.0358 | 0.0 |
| 10 | 0.1003 | 0.0789 | 27.1882 | 0.0149 | 0.028 | 0.0 |
| 11 | 0.0954 | 0.0851 | 12.0466 | 0.0037 | 0.0169 | 0.0023 |
| 12 | 0.0904 | 0.079 | 14.4234 | 0.0051 | 0.0177 | 0.0004 |
| 13 | 0.0883 | 0.0801 | 10.1906 | 0.0019 | 0.0145 | 0.0112 |
| 14 | 0.0917 | 0.0815 | 12.5093 | 0.0038 | 0.0166 | 0.0017 |
| 15 | 0.088 | 0.0819 | 7.4668 | -0.0003 | 0.0125 | 0.0619 |
| 16 | 0.0842 | 0.0843 | -0.0289 | -0.0063 | 0.0063 | 0.994 |

## M7 AI judgment

- AI (Claude) helped me write the first version of the cleaning code, SQL, experiment analysis and dashboard. I reviewed the outputs, set up the GitHub repo and Streamlit deployment myself, and checked the numbers against the question definitions.
-- How I checked it: I compared the dashboard numbers with the SQL answers for night orders since launch (margin per order about -24.4, repeat rate 85.7%, on-time 80.3%) and they matched. I also checked that the row counts in data_quality.csv reconcile from 340,249 raw rows to 316,981 delivered orders.
- One place it was wrong: the dashboard's first view mixes all 16 weeks together, so the headline numbers (margin per order 84.0, repeat rate 93.2%) did not match the "since launch" definitions in the question sheet. The numbers match only after filtering to night orders in the launch weeks.
- A judgment call to be aware of: the AI deducted refunds inside the 22% margin on goods. If the full refunded amount is lost instead, night margin is about -34 rather than -24, so the conclusion stays the same.
