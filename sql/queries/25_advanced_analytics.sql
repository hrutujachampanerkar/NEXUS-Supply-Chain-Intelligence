-- ============================================================================
-- NEXUS: 26 Advanced Analytical SQL Queries (SQLite & PostgreSQL Compatible)
-- Each query begins with a -- QXX: header documenting the business question.
-- ============================================================================

-- Q01: Executive KPI summary across procurement, delivery SLA & inventory risk
SELECT * FROM vw_executive_kpis;

-- Q02: Top 10 suppliers ranked by performance score using RANK() window function
SELECT
    RANK() OVER (ORDER BY performance_score DESC) AS perf_rank,
    supplier_node_id,
    supplier_node_name,
    performance_score,
    on_time_delivery_pct,
    risk_tier
FROM supplier_performance
LIMIT 10;

-- Q03: Dense rank of product categories by total procurement spend
SELECT
    DENSE_RANK() OVER (ORDER BY total_spend DESC) AS spend_rank,
    category_name,
    total_spend,
    order_count,
    avg_unit_price
FROM vw_procurement_by_category;

-- Q04: INNER JOIN procurement orders with category & product dimension details
SELECT
    c.category_name,
    pr.product_name,
    COUNT(*) AS orders,
    ROUND(SUM(p.procurement_spend), 2) AS spend
FROM fact_procurement p
INNER JOIN dim_product pr ON p.product_card_id = pr.product_card_id
INNER JOIN dim_category c ON p.category_id = c.category_id
GROUP BY c.category_name, pr.product_name
ORDER BY spend DESC
LIMIT 15;

-- Q05: LEFT JOIN shipments with World Bank LPI macro indicators by country
SELECT
    l.order_country,
    l.country_iso3,
    l.lpi_overall,
    COUNT(s.order_id) AS shipments,
    ROUND(AVG(s.is_late_delivery) * 100.0, 2) AS late_pct
FROM dim_location l
LEFT JOIN fact_shipments s ON l.country_iso3 = s.country_iso3
GROUP BY l.order_country, l.country_iso3, l.lpi_overall
ORDER BY late_pct DESC;

-- Q06: CTE - Suppliers exceeding 50% late delivery rate with high spend exposure
WITH high_risk AS (
    SELECT supplier_node_id, supplier_node_name, total_spend, late_delivery_pct, performance_score
    FROM supplier_performance
    WHERE late_delivery_pct > 50.0
)
SELECT * FROM high_risk ORDER BY total_spend DESC;

-- Q07: Month-over-Month (MoM) procurement spend growth using LAG()
WITH monthly AS (
    SELECT order_year_month, ROUND(SUM(procurement_spend), 2) AS spend
    FROM fact_procurement
    GROUP BY order_year_month
)
SELECT
    order_year_month,
    spend,
    LAG(spend) OVER (ORDER BY order_year_month) AS prev_month_spend,
    ROUND((spend - LAG(spend) OVER (ORDER BY order_year_month)) * 100.0 /
          NULLIF(LAG(spend) OVER (ORDER BY order_year_month), 0), 2) AS mom_growth_pct
FROM monthly
ORDER BY order_year_month;

-- Q08: Running cumulative procurement spend across months
SELECT
    order_year_month,
    ROUND(SUM(procurement_spend), 2) AS monthly_spend,
    ROUND(SUM(SUM(procurement_spend)) OVER (ORDER BY order_year_month), 2) AS cumulative_spend
FROM fact_procurement
GROUP BY order_year_month
ORDER BY order_year_month;

-- Q09: 3-month moving average of order volume and spend
WITH monthly AS (
    SELECT order_year_month, COUNT(*) AS orders, SUM(procurement_spend) AS spend
    FROM fact_procurement
    GROUP BY order_year_month
)
SELECT
    order_year_month,
    orders,
    ROUND(AVG(orders) OVER (ORDER BY order_year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS orders_ma_3m,
    ROUND(AVG(spend) OVER (ORDER BY order_year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS spend_ma_3m
FROM monthly
ORDER BY order_year_month;

-- Q10: Shipping mode SLA comparison with CASE-based SLA rating
SELECT
    shipping_mode,
    COUNT(*) AS shipments,
    ROUND(AVG(days_shipment_scheduled), 2) AS avg_sched_days,
    ROUND(AVG(days_shipping_real), 2) AS avg_actual_days,
    ROUND(AVG(is_on_time) * 100.0, 2) AS on_time_pct,
    CASE
        WHEN AVG(is_on_time) >= 0.70 THEN 'Meets SLA'
        WHEN AVG(is_on_time) >= 0.50 THEN 'Watchlist'
        ELSE 'SLA Breach Risk'
    END AS sla_status
FROM fact_shipments
GROUP BY shipping_mode
ORDER BY on_time_pct ASC;

-- Q11: Subquery - Orders with spend above the global average order value
SELECT
    COUNT(*) AS above_avg_orders,
    ROUND(SUM(procurement_spend), 2) AS spend_share
FROM fact_procurement
WHERE procurement_spend > (SELECT AVG(procurement_spend) FROM fact_procurement);

-- Q12: Delay bucket breakdown & percentage share of total shipments
SELECT
    delay_bucket,
    COUNT(*) AS shipments,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM fact_shipments), 2) AS share_pct
FROM fact_shipments
GROUP BY delay_bucket
ORDER BY shipments DESC;

-- Q13: Quarterly procurement spend & year-quarter trend
SELECT
    d.year,
    d.quarter,
    COUNT(*) AS orders,
    ROUND(SUM(p.procurement_spend), 2) AS quarterly_spend
FROM fact_procurement p
INNER JOIN dim_date d ON p.date_key = d.date_key
GROUP BY d.year, d.quarter
ORDER BY d.year, d.quarter;

-- Q14: Weekday vs Weekend order volume and late delivery rate
SELECT
    CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS shipments,
    ROUND(AVG(s.is_late_delivery) * 100.0, 2) AS late_pct,
    ROUND(AVG(s.delivery_delay_days), 2) AS avg_delay_days
FROM fact_shipments s
INNER JOIN dim_date d ON s.date_key = d.date_key
GROUP BY d.is_weekend;

-- Q15: Top 10 highest-spend countries with at-risk spend calculation
SELECT
    order_country,
    market,
    shipment_count,
    total_spend,
    late_delivery_pct,
    ROUND(total_spend * late_delivery_pct / 100.0, 2) AS estimated_at_risk_spend
FROM vw_corridor_risk
ORDER BY total_spend DESC
LIMIT 10;

-- Q16: Category spend share percentage using SUM() OVER ()
SELECT
    category_name,
    total_spend,
    ROUND(total_spend * 100.0 / SUM(total_spend) OVER (), 2) AS spend_share_pct
FROM vw_procurement_by_category
ORDER BY total_spend DESC;

-- Q17: Supplier dependency - Cumulative spend share for Pareto identification
SELECT
    supplier_node_id,
    supplier_node_name,
    total_spend,
    spend_share_pct,
    ROUND(SUM(spend_share_pct) OVER (ORDER BY total_spend DESC), 2) AS cumulative_share_pct
FROM supplier_performance
ORDER BY total_spend DESC;

-- Q18: Critical stockout SKUs ranked by stockout risk score
SELECT
    product_name,
    category_name,
    current_stock,
    safety_stock,
    reorder_point,
    days_of_supply,
    stockout_risk_score,
    recommended_reorder_qty
FROM vw_inventory_alerts
WHERE stock_status = 'Critical Stockout Risk';

-- Q19: Excess inventory value tied up by product category
SELECT
    category_name,
    COUNT(*) AS excess_skus,
    ROUND(SUM(estimated_inventory_value), 2) AS excess_value_usd
FROM fact_inventory
WHERE stock_status = 'Excess Inventory'
GROUP BY category_name
ORDER BY excess_value_usd DESC;

-- Q20: Inventory turnover tier classification with CASE
SELECT
    CASE
        WHEN inventory_turnover_ratio >= 10 THEN 'Fast Moving (10x+)'
        WHEN inventory_turnover_ratio >= 5 THEN 'Moderate (5x-10x)'
        ELSE 'Slow Moving (<5x)'
    END AS velocity_tier,
    COUNT(*) AS sku_count,
    ROUND(AVG(days_of_supply), 1) AS avg_days_of_supply
FROM fact_inventory
GROUP BY velocity_tier
ORDER BY sku_count DESC;

-- Q21: ML predicted high-risk shipments aggregated by shipping mode
SELECT
    shipping_mode,
    COUNT(*) AS total_scored,
    SUM(CASE WHEN predicted_risk_tier = 'High Risk' THEN 1 ELSE 0 END) AS high_risk_shipments,
    ROUND(AVG(predicted_delay_probability) * 100.0, 2) AS avg_delay_prob_pct
FROM shipment_delay_predictions
GROUP BY shipping_mode
ORDER BY avg_delay_prob_pct DESC;

-- Q22: Forward demand forecast vs trailing validation window summary
SELECT
    segment,
    COUNT(*) AS months,
    ROUND(AVG(actual_demand_units), 1) AS avg_actual_units,
    ROUND(AVG(forecast_demand_units), 1) AS avg_forecast_units
FROM fact_demand_forecast
GROUP BY segment;

-- Q23: Regional market exposure comparing order volume, spend & LPI risk
SELECT
    s.market,
    COUNT(*) AS orders,
    ROUND(SUM(s.procurement_spend), 2) AS market_spend,
    ROUND(AVG(s.is_late_delivery) * 100.0, 2) AS late_pct,
    ROUND(AVG(l.lpi_overall), 2) AS avg_lpi_score
FROM fact_shipments s
LEFT JOIN dim_location l ON s.country_iso3 = l.country_iso3
GROUP BY s.market
ORDER BY market_spend DESC;

-- Q24: Stockout risk predictions joined with category spend context
SELECT
    sr.predicted_stockout_tier,
    COUNT(*) AS sku_count,
    SUM(sr.recommended_reorder_qty_adj) AS total_reorder_units,
    ROUND(AVG(sr.estimated_coverage_days_adj), 1) AS avg_adj_coverage_days
FROM stockout_risk_predictions sr
GROUP BY sr.predicted_stockout_tier
ORDER BY avg_adj_coverage_days ASC;

-- Q25: Supplier count and average performance score by risk tier
SELECT
    risk_tier,
    COUNT(*) AS supplier_count,
    ROUND(AVG(performance_score), 2) AS avg_score,
    ROUND(SUM(total_spend), 2) AS tier_spend
FROM supplier_performance
GROUP BY risk_tier
ORDER BY avg_score DESC;

-- Q26: Discount impact on order benefit/margin across customer markets
SELECT
    market,
    ROUND(SUM(order_item_discount), 2) AS total_discounts,
    ROUND(SUM(procurement_spend), 2) AS net_spend,
    ROUND(SUM(benefit_per_order), 2) AS total_benefit,
    ROUND(SUM(order_item_discount) * 100.0 / NULLIF(SUM(procurement_spend) + SUM(order_item_discount), 0), 2) AS avg_discount_pct
FROM fact_procurement
GROUP BY market
ORDER BY net_spend DESC;
