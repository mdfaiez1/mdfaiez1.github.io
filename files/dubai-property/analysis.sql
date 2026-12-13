-- =====================================================================
-- Dubai property sales 2026  |  Dubai Land Department open data
-- Author: Mohammad Faiez  |  Engine: DuckDB
-- Table: sales  (data/dld_sales_2026_clean.csv, built by clean_dld.py)
-- Data: 149,150 sales registered 1 Jan - 11 Dec 2026. December is partial, so monthly trends use Jan-Nov.
-- Price statistics use apartments and villas only, and skip rows flagged in cleaning (price_sample = true).
-- =====================================================================

-- Q1. Reconcile with DLD's published first-half figures -------------------------------------
-- DLD reported about 86,000 sales worth AED 286.4bn for Jan-Jun 2026
-- (ready: 27,160 / AED 146.7bn; off-plan: 58,840 / AED 139.8bn).
SELECT offplan,
       COUNT(*)                          AS sales,
       ROUND(SUM(value_aed) / 1e9, 1)    AS value_aed_bn
FROM sales
WHERE txn_date < TIMESTAMP '2026-07-01'
GROUP BY ROLLUP (offplan)
ORDER BY offplan NULLS LAST;


-- Q2. Monthly activity: sales, value, off-plan share -------------------------------------------
SELECT month,
       COUNT(*)                                                         AS sales,
       ROUND(SUM(value_aed) / 1e9, 1)                                   AS value_aed_bn,
       ROUND(100.0 * AVG(CASE WHEN offplan = 'Off-plan' THEN 1 ELSE 0 END), 1) AS offplan_share_pct,
       ROUND(100.0 * (COUNT(*) / LAG(COUNT(*)) OVER (ORDER BY month) - 1), 1)   AS sales_mom_pct
FROM sales
WHERE full_month
GROUP BY month
ORDER BY month;


-- Q3. First half vs July-November (monthly averages, so the different lengths compare fairly)
SELECT CASE WHEN txn_date < TIMESTAMP '2026-07-01' THEN '1. Jan-Jun' ELSE '2. Jul-Nov' END AS period,
       COUNT(DISTINCT month)                                         AS months,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT month))                 AS sales_per_month,
       ROUND(SUM(value_aed) / 1e9 / COUNT(DISTINCT month), 1)        AS value_bn_per_month,
       ROUND(100.0 * AVG(CASE WHEN offplan = 'Off-plan' THEN 1 ELSE 0 END), 1) AS offplan_share_pct
FROM sales
WHERE full_month
GROUP BY 1
ORDER BY 1;


-- Q4. What is being sold: segment mix ----------------------------------------------------------
SELECT segment,
       COUNT(*)                                                  AS sales,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)        AS share_of_sales_pct,
       ROUND(100.0 * SUM(value_aed) / SUM(SUM(value_aed)) OVER (), 1) AS share_of_value_pct
FROM sales
GROUP BY segment
ORDER BY sales DESC;


-- Q5. Apartments: price by bedrooms, off-plan vs ready -----------------------------------------
SELECT rooms,
       offplan,
       COUNT(*)                                 AS sales,
       ROUND(MEDIAN(value_aed) / 1e6, 2)        AS median_price_aed_m,
       ROUND(MEDIAN(size_sqm), 0)               AS median_size_sqm,
       ROUND(MEDIAN(price_per_sqft), 0)         AS median_aed_per_sqft
FROM sales
WHERE price_sample AND segment = 'Apartment'
  AND rooms IN ('Studio', '1 bed', '2 bed', '3 bed', '4 bed')
GROUP BY rooms, offplan
ORDER BY rooms, offplan;


-- Q6. Price bands for homes (apartments and villas) --------------------------------------------
SELECT CASE WHEN value_aed <  1e6 THEN '1. Under 1M'
            WHEN value_aed <  2e6 THEN '2. 1-2M'
            WHEN value_aed <  3e6 THEN '3. 2-3M'
            WHEN value_aed <  5e6 THEN '4. 3-5M'
            WHEN value_aed < 10e6 THEN '5. 5-10M'
            ELSE '6. 10M+' END                                 AS price_band_aed,
       COUNT(*)                                                AS sales,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)      AS share_pct,
       ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY MIN(value_aed)) / SUM(COUNT(*)) OVER (), 1) AS cumulative_pct
FROM sales
WHERE price_sample
GROUP BY 1
ORDER BY 1;


-- Q7. Busiest areas (all sales), with share of the market -------------------------------------
SELECT area_known_as                                             AS area,
       area                                                      AS dld_area_name,
       COUNT(*)                                                  AS sales,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)        AS share_pct,
       ROUND(SUM(value_aed) / 1e9, 1)                            AS value_aed_bn,
       ROUND(100.0 * AVG(CASE WHEN offplan = 'Off-plan' THEN 1 ELSE 0 END)) AS offplan_pct,
       RANK() OVER (ORDER BY COUNT(*) DESC)                      AS rank_by_sales
FROM sales
GROUP BY 1, 2
QUALIFY rank_by_sales <= 15
ORDER BY sales DESC;


-- Q8. Apartment price per sq ft by area (areas with 500+ apartment sales) ----------------------
SELECT area_known_as                                  AS area,
       COUNT(*)                                       AS apartment_sales,
       ROUND(MEDIAN(price_per_sqft))                  AS median_aed_per_sqft,
       ROUND(QUANTILE_CONT(price_per_sqft, 0.25))     AS p25_aed_per_sqft,
       ROUND(QUANTILE_CONT(price_per_sqft, 0.75))     AS p75_aed_per_sqft,
       ROUND(MEDIAN(value_aed) / 1e6, 2)              AS median_price_aed_m
FROM sales
WHERE price_sample AND segment = 'Apartment'
GROUP BY 1
HAVING COUNT(*) >= 500
ORDER BY median_aed_per_sqft DESC;


-- Q9. Where activity grew or shrank: Jan-Jun vs Jul-Nov, sales per month ----------------------
-- Established areas = 100+ sales a month in the first half. New hot spots = under 50 a month in the
-- first half and 150+ since July, which is usually a big off-plan launch.
WITH p AS (
    SELECT area_known_as AS area,
           COUNT(*) FILTER (WHERE txn_date <  TIMESTAMP '2026-07-01') / 6.0 AS h1_per_month,
           COUNT(*) FILTER (WHERE txn_date >= TIMESTAMP '2026-07-01') / 5.0 AS jul_nov_per_month
    FROM sales
    WHERE full_month
    GROUP BY 1
)
SELECT CASE WHEN h1_per_month >= 100 THEN 'Established area' ELSE 'New hot spot' END AS kind,
       area,
       ROUND(h1_per_month)                                   AS h1_sales_per_month,
       ROUND(jul_nov_per_month)                              AS jul_nov_sales_per_month,
       ROUND(100.0 * (jul_nov_per_month / h1_per_month - 1)) AS change_pct
FROM p
WHERE h1_per_month >= 100 OR (h1_per_month < 50 AND jul_nov_per_month >= 150)
ORDER BY kind, change_pct DESC;


-- Q10. Monthly median apartment price per sq ft, off-plan vs ready ------------------------------
SELECT month,
       ROUND(MEDIAN(price_per_sqft) FILTER (WHERE offplan = 'Off-plan')) AS offplan_aed_per_sqft,
       ROUND(MEDIAN(price_per_sqft) FILTER (WHERE offplan = 'Ready'))    AS ready_aed_per_sqft,
       COUNT(*)                                                           AS apartment_sales
FROM sales
WHERE price_sample AND segment = 'Apartment' AND full_month
GROUP BY month
ORDER BY month;


-- Q11. Mix check: is the median price per sq ft moving because prices changed, or because the
-- mix of areas changed? Compare each area's own median in Jan-Jun vs Jul-Nov (areas with 200+ sales in both).
WITH a AS (
    SELECT area_known_as AS area,
           MEDIAN(price_per_sqft) FILTER (WHERE txn_date <  TIMESTAMP '2026-07-01') AS h1,
           MEDIAN(price_per_sqft) FILTER (WHERE txn_date >= TIMESTAMP '2026-07-01') AS h2,
           COUNT(*) FILTER (WHERE txn_date <  TIMESTAMP '2026-07-01')                AS n1,
           COUNT(*) FILTER (WHERE txn_date >= TIMESTAMP '2026-07-01')                AS n2
    FROM sales
    WHERE price_sample AND segment = 'Apartment' AND full_month
    GROUP BY 1
)
SELECT COUNT(*)                                                      AS areas_compared,
       ROUND(MEDIAN(100.0 * (h2 / h1 - 1)), 1)                       AS median_area_price_change_pct,
       SUM(CASE WHEN h2 > h1 THEN 1 ELSE 0 END)                      AS areas_up,
       SUM(CASE WHEN h2 < h1 THEN 1 ELSE 0 END)                      AS areas_down
FROM a
WHERE n1 >= 200 AND n2 >= 200;


-- Q12. Top-end sales: homes at AED 10M and above, by area ---------------------------------------
SELECT area_known_as AS area,
       COUNT(*)                         AS sales_10m_plus,
       ROUND(SUM(value_aed) / 1e9, 2)   AS value_aed_bn,
       ROUND(MEDIAN(value_aed) / 1e6, 1) AS median_price_aed_m
FROM sales
WHERE price_sample AND value_aed >= 10e6
GROUP BY 1
ORDER BY sales_10m_plus DESC
LIMIT 10;
