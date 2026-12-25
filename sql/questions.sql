-- Q1
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, ROUND(SUM(gmv-refund)) AS net_gmv FROM orders WHERE since_launch=1 GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT ROUND(100.0*SUM(band='night')/COUNT(*),2) AS night_share_pct FROM orders WHERE since_launch=1;
-- Q4
SELECT band, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch=1 GROUP BY band;
-- Q5
SELECT band, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch=1 GROUP BY band;
-- Q6
WITH m AS (SELECT band, COUNT(*) n, SUM(0.22*(gmv-discount-refund)+delivery_fee-rider_cost_per_order-7) c
 FROM orders WHERE since_launch=1 GROUP BY band),
s AS (SELECT 2300.0 * (SELECT COUNT(*) FROM stores WHERE night_enabled=1)
 * (SELECT CAST(julianday(MAX(night_date))-julianday('2026-09-28')+1 AS INT) FROM orders) AS cost)
SELECT band, ROUND((c - CASE band WHEN 'night' THEN s.cost ELSE 0 END)/n,2) AS cm_per_order FROM m, s;
-- Q7
WITH m AS (SELECT city, COUNT(*) n, SUM(0.22*(gmv-discount-refund)+delivery_fee-rider_cost_per_order-7) c
 FROM orders WHERE since_launch=1 AND band='night' GROUP BY city),
s AS (SELECT city, COUNT(*)*2300.0*(SELECT CAST(julianday(MAX(night_date))-julianday('2026-09-28')+1 AS INT) FROM orders) cost
 FROM stores WHERE night_enabled=1 GROUP BY city)
SELECT city, ROUND((c-cost)/n,2) AS cm_per_night_order FROM m JOIN s USING(city) ORDER BY cm_per_night_order;
-- Q8
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS night_repeat_pct FROM
 (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch=1 AND band='night' GROUP BY customer_id);
-- Q9
SELECT band, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch=1 GROUP BY band;
-- Q12
SELECT e.experiment_group, COUNT(DISTINCT e.customer_id) AS users, COUNT(o.order_id) AS night_orders,
 ROUND(1.0*COUNT(o.order_id)/COUNT(DISTINCT e.customer_id),4) AS per_user
FROM experiment e LEFT JOIN orders o ON o.customer_id=e.customer_id AND o.band='night' AND o.since_launch=1
GROUP BY e.experiment_group;
