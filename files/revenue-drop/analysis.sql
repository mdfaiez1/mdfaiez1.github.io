-- =====================================================================
-- Revenue Drop & Funnel Diagnostics  |  NoorMart (fictional UAE online store)
-- Author: Mohammad Faiez  |  Engine: DuckDB (standard SQL; runs in PostgreSQL with minor changes)
-- Question: Net revenue fell ~13% in October 2026 vs September.
--           Was it traffic, conversion, order value, product mix or refunds?
-- Tables: users, sessions, orders, order_items (simulated data)
-- =====================================================================

-- Q1. Monthly KPI table ------------------------------------------------
-- Sessions, orders, conversion rate, average order value, refunds, net revenue
WITH item_totals AS (
    SELECT order_id,
           SUM(unit_price * quantity - discount)                              AS order_value,
           SUM(CASE WHEN refunded = 1 THEN unit_price * quantity - discount ELSE 0 END) AS refund_value
    FROM order_items
    GROUP BY order_id
),
monthly_orders AS (
    SELECT DATE_TRUNC('month', o.order_date) AS month,
           COUNT(*)                          AS orders,
           SUM(t.order_value)                AS order_value,
           SUM(t.refund_value)               AS refunds
    FROM orders o
    JOIN item_totals t USING (order_id)
    GROUP BY 1
),
monthly_sessions AS (
    SELECT DATE_TRUNC('month', session_date) AS month, COUNT(*) AS sessions
    FROM sessions
    GROUP BY 1
)
SELECT s.month,
       s.sessions,
       o.orders,
       ROUND(100.0 * o.orders / s.sessions, 2)        AS conversion_rate_pct,
       ROUND(o.order_value / o.orders, 2)             AS avg_order_value,
       ROUND(100.0 * o.refunds / o.order_value, 2)    AS refund_rate_pct,
       ROUND(o.order_value - o.refunds, 0)            AS net_revenue,
       ROUND(100.0 * ((o.order_value - o.refunds)
             / LAG(o.order_value - o.refunds) OVER (ORDER BY s.month) - 1), 1) AS net_revenue_mom_pct
FROM monthly_sessions s
JOIN monthly_orders  o USING (month)
ORDER BY s.month;


-- Q2. Revenue bridge: September -> October ------------------------------
-- Net revenue = Sessions x Conversion x AOV x (1 - Refund rate)
-- Swap one driver at a time (sequential substitution) to size each effect in AED.
WITH item_totals AS (
    SELECT order_id,
           SUM(unit_price * quantity - discount) AS order_value,
           SUM(CASE WHEN refunded = 1 THEN unit_price * quantity - discount ELSE 0 END) AS refund_value
    FROM order_items GROUP BY order_id
),
m AS (
    SELECT DATE_TRUNC('month', s.session_date) AS month,
           COUNT(DISTINCT s.session_id)        AS sessions,
           COUNT(DISTINCT o.order_id)          AS orders,
           SUM(t.order_value)                  AS order_value,
           SUM(t.refund_value)                 AS refunds
    FROM sessions s
    LEFT JOIN orders o      ON o.session_id = s.session_id
    LEFT JOIN item_totals t ON t.order_id   = o.order_id
    WHERE s.session_date >= DATE '2026-09-01'
    GROUP BY 1
),
d AS (
    SELECT month, sessions,
           orders * 1.0 / sessions     AS cr,
           order_value / orders        AS aov,
           refunds / order_value       AS rr
    FROM m
),
p AS (
    SELECT a.sessions s0, a.cr cr0, a.aov aov0, a.rr rr0,
           b.sessions s1, b.cr cr1, b.aov aov1, b.rr rr1
    FROM d a, d b
    WHERE a.month = DATE '2026-09-01' AND b.month = DATE '2026-10-01'
)
SELECT 'September net revenue' AS step, ROUND(s0*cr0*aov0*(1-rr0)) AS aed FROM p
UNION ALL SELECT 'Traffic effect',        ROUND(s1*cr0*aov0*(1-rr0) - s0*cr0*aov0*(1-rr0)) FROM p
UNION ALL SELECT 'Conversion effect',     ROUND(s1*cr1*aov0*(1-rr0) - s1*cr0*aov0*(1-rr0)) FROM p
UNION ALL SELECT 'Order value effect',    ROUND(s1*cr1*aov1*(1-rr0) - s1*cr1*aov0*(1-rr0)) FROM p
UNION ALL SELECT 'Refund effect',         ROUND(s1*cr1*aov1*(1-rr1) - s1*cr1*aov1*(1-rr0)) FROM p
UNION ALL SELECT 'October net revenue',   ROUND(s1*cr1*aov1*(1-rr1)) FROM p;


-- Q3. Funnel by device, with month-on-month change (window function) -----
WITH f AS (
    SELECT DATE_TRUNC('month', session_date) AS month, device,
           COUNT(*)              AS sessions,
           SUM(viewed_product)   AS viewed,
           SUM(added_to_cart)    AS carted,
           SUM(started_checkout) AS checkout,
           SUM(purchased)        AS purchased
    FROM sessions
    WHERE session_date >= DATE '2026-08-01'
    GROUP BY 1, 2
)
SELECT month, device, sessions,
       ROUND(100.0 * viewed    / sessions, 1) AS view_rate,
       ROUND(100.0 * carted    / viewed,   1) AS cart_rate,
       ROUND(100.0 * checkout  / carted,   1) AS checkout_rate,
       ROUND(100.0 * purchased / checkout, 1) AS payment_success_rate,
       ROUND(100.0 * purchased / checkout, 1)
         - LAG(ROUND(100.0 * purchased / checkout, 1)) OVER (PARTITION BY device ORDER BY month) AS payment_rate_change_pts
FROM f
ORDER BY device, month;


-- Q4. When exactly did it break? Daily payment success on Mobile App, 7-day rolling average
WITH daily AS (
    SELECT session_date,
           SUM(started_checkout) AS checkout,
           SUM(purchased)        AS purchased
    FROM sessions
    WHERE device = 'Mobile App' AND session_date BETWEEN DATE '2026-09-08' AND DATE '2026-10-20'
    GROUP BY 1
)
SELECT session_date,
       ROUND(100.0 * purchased / checkout, 1) AS payment_success_pct,
       ROUND(100.0 * SUM(purchased) OVER w / SUM(checkout) OVER w, 1) AS rolling_7d_pct
FROM daily
WINDOW w AS (ORDER BY session_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
ORDER BY session_date;


-- Q5. Product mix: share of items and average price by category ---------
SELECT DATE_TRUNC('month', o.order_date) AS month,
       i.category,
       COUNT(*)                                                     AS items,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY DATE_TRUNC('month', o.order_date)), 1) AS item_share_pct,
       ROUND(AVG(i.unit_price - i.discount), 2)                     AS avg_net_price
FROM order_items i
JOIN orders o USING (order_id)
WHERE o.order_date >= DATE '2026-09-01'
GROUP BY 1, 2
ORDER BY 2, 1;


-- Q6. Refund rate by category -----------------------------------------
SELECT i.category,
       ROUND(100.0 * SUM(CASE WHEN o.order_date <  DATE '2026-10-01' AND i.refunded = 1 THEN 1 ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN o.order_date <  DATE '2026-10-01' THEN 1 ELSE 0 END), 0), 1) AS refund_rate_jun_sep_pct,
       ROUND(100.0 * SUM(CASE WHEN o.order_date >= DATE '2026-10-01' AND i.refunded = 1 THEN 1 ELSE 0 END)
                   / NULLIF(SUM(CASE WHEN o.order_date >= DATE '2026-10-01' THEN 1 ELSE 0 END), 0), 1) AS refund_rate_oct_pct
FROM order_items i
JOIN orders o USING (order_id)
GROUP BY 1
ORDER BY refund_rate_oct_pct DESC;


-- Q7. Cohort retention: % of customers who order again, by first-order month
WITH firsts AS (
    SELECT user_id, MIN(DATE_TRUNC('month', order_date)) AS cohort
    FROM orders GROUP BY 1
),
activity AS (
    SELECT DISTINCT o.user_id, f.cohort,
           DATEDIFF('month', f.cohort, DATE_TRUNC('month', o.order_date)) AS months_since
    FROM orders o JOIN firsts f USING (user_id)
)
SELECT cohort,
       COUNT(DISTINCT CASE WHEN months_since = 0 THEN user_id END) AS customers,
       -- NULL where the cohort has not had that many months yet (data ends Oct 2026)
       CASE WHEN cohort + INTERVAL 1 MONTH <= DATE '2026-10-01' THEN
         ROUND(100.0 * COUNT(DISTINCT CASE WHEN months_since = 1 THEN user_id END)
                     / COUNT(DISTINCT CASE WHEN months_since = 0 THEN user_id END), 1) END AS m1_pct,
       CASE WHEN cohort + INTERVAL 2 MONTH <= DATE '2026-10-01' THEN
         ROUND(100.0 * COUNT(DISTINCT CASE WHEN months_since = 2 THEN user_id END)
                     / COUNT(DISTINCT CASE WHEN months_since = 0 THEN user_id END), 1) END AS m2_pct,
       CASE WHEN cohort + INTERVAL 3 MONTH <= DATE '2026-10-01' THEN
         ROUND(100.0 * COUNT(DISTINCT CASE WHEN months_since = 3 THEN user_id END)
                     / COUNT(DISTINCT CASE WHEN months_since = 0 THEN user_id END), 1) END AS m3_pct
FROM activity
GROUP BY cohort
ORDER BY cohort;


-- Q8. Revenue lost to the Mobile App payment issue (estimate) ------------
-- Apply September's Mobile App payment success rate to October's Mobile App checkouts.
WITH r AS (
    SELECT DATE_TRUNC('month', session_date) AS month,
           SUM(started_checkout) AS checkout,
           SUM(purchased)        AS purchased
    FROM sessions
    WHERE device = 'Mobile App' AND session_date >= DATE '2026-09-01'
    GROUP BY 1
),
aov AS (
    SELECT SUM(i.unit_price * i.quantity - i.discount) / COUNT(DISTINCT i.order_id) AS oct_aov
    FROM order_items i JOIN orders o USING (order_id)
    WHERE o.order_date >= DATE '2026-10-01' AND o.device = 'Mobile App'
)
SELECT oc.checkout                                         AS oct_app_checkouts,
       oc.purchased                                        AS oct_app_orders,
       ROUND(oc.checkout * (se.purchased * 1.0 / se.checkout)) AS expected_orders_at_sep_rate,
       ROUND(oc.checkout * (se.purchased * 1.0 / se.checkout)) - oc.purchased AS lost_orders,
       ROUND((ROUND(oc.checkout * (se.purchased * 1.0 / se.checkout)) - oc.purchased) * aov.oct_aov) AS est_lost_revenue_aed
FROM r se, r oc, aov
WHERE se.month = DATE '2026-09-01' AND oc.month = DATE '2026-10-01';


-- Q9. Checks: was the conversion drop limited to one segment? ----------
-- If one channel, emirate or customer type explained it, it would show up here.
-- Result: conversion fell by a similar amount everywhere, which points back to the device/payment step.
WITH first_visit AS (
    SELECT user_id, MIN(session_date) AS first_day FROM sessions GROUP BY user_id   -- over all months, not just Sep-Oct
),
s AS (
    SELECT s.*, u.emirate,
           CASE WHEN s.session_date - f.first_day < 30 THEN 'New (first 30 days)' ELSE 'Returning' END AS customer_type
    FROM sessions s
    JOIN users u       USING (user_id)
    JOIN first_visit f USING (user_id)
    WHERE s.session_date >= DATE '2026-09-01'
)
SELECT 'Traffic channel' AS cut, traffic_channel AS segment,
       ROUND(100.0 * SUM(purchased) FILTER (WHERE MONTH(session_date) = 9)  / COUNT(*) FILTER (WHERE MONTH(session_date) = 9), 2)  AS sep_conversion_pct,
       ROUND(100.0 * SUM(purchased) FILTER (WHERE MONTH(session_date) = 10) / COUNT(*) FILTER (WHERE MONTH(session_date) = 10), 2) AS oct_conversion_pct
FROM s GROUP BY 1, 2
UNION ALL
SELECT 'Emirate', emirate,
       ROUND(100.0 * SUM(purchased) FILTER (WHERE MONTH(session_date) = 9)  / COUNT(*) FILTER (WHERE MONTH(session_date) = 9), 2),
       ROUND(100.0 * SUM(purchased) FILTER (WHERE MONTH(session_date) = 10) / COUNT(*) FILTER (WHERE MONTH(session_date) = 10), 2)
FROM s GROUP BY 1, 2
UNION ALL
SELECT 'Customer type', customer_type,
       ROUND(100.0 * SUM(purchased) FILTER (WHERE MONTH(session_date) = 9)  / COUNT(*) FILTER (WHERE MONTH(session_date) = 9), 2),
       ROUND(100.0 * SUM(purchased) FILTER (WHERE MONTH(session_date) = 10) / COUNT(*) FILTER (WHERE MONTH(session_date) = 10), 2)
FROM s GROUP BY 1, 2
ORDER BY 1, 2;
