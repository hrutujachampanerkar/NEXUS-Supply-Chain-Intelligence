-- NEXUS Reusable Business Metric Views (SQLite & PostgreSQL compatible)

DROP VIEW IF EXISTS vw_executive_kpis;
CREATE VIEW vw_executive_kpis AS
SELECT
    (SELECT COUNT(*) FROM dim_supplier) AS total_suppliers,
    ROUND(SUM(p.procurement_spend), 2) AS total_procurement_spend,
    COUNT(DISTINCT p.order_id) AS total_orders,
    ROUND(AVG(p.procurement_spend), 2) AS avg_order_value,
    SUM(p.order_item_quantity) AS total_units,
    ROUND((SELECT AVG(is_on_time) * 100.0 FROM fact_shipments), 2) AS on_time_delivery_pct,
    ROUND((SELECT AVG(delivery_delay_days) FROM fact_shipments), 2) AS avg_delivery_delay_days,
    (SELECT COUNT(*) FROM supplier_performance WHERE risk_tier IN ('High risk', 'Needs monitoring')) AS watchlist_suppliers,
    (SELECT COUNT(*) FROM fact_inventory WHERE stock_status = 'Critical Stockout Risk') AS critical_stockout_skus
FROM fact_procurement p;

DROP VIEW IF EXISTS vw_supplier_scorecard;
CREATE VIEW vw_supplier_scorecard AS
SELECT
    s.rank,
    s.supplier_node_id,
    s.supplier_node_name,
    s.department,
    s.primary_market,
    s.order_count,
    s.total_spend,
    s.spend_share_pct,
    s.on_time_delivery_pct,
    s.avg_delay_days,
    s.performance_score,
    s.risk_tier,
    s.provenance
FROM supplier_performance s
ORDER BY s.rank ASC;

DROP VIEW IF EXISTS vw_procurement_by_category;
CREATE VIEW vw_procurement_by_category AS
SELECT
    p.category_id,
    c.category_name,
    c.department_name,
    COUNT(*) AS order_count,
    SUM(p.order_item_quantity) AS total_units,
    ROUND(SUM(p.procurement_spend), 2) AS total_spend,
    ROUND(AVG(p.unit_cost_proxy), 2) AS avg_unit_price
FROM fact_procurement p
INNER JOIN dim_category c ON p.category_id = c.category_id
GROUP BY p.category_id, c.category_name, c.department_name
ORDER BY total_spend DESC;

DROP VIEW IF EXISTS vw_corridor_risk;
CREATE VIEW vw_corridor_risk AS
SELECT
    s.country_iso3,
    l.order_country,
    l.market,
    COUNT(*) AS shipment_count,
    ROUND(SUM(s.procurement_spend), 2) AS total_spend,
    ROUND(AVG(s.is_late_delivery) * 100.0, 2) AS late_delivery_pct,
    ROUND(AVG(s.delivery_delay_days), 2) AS avg_delay_days,
    l.lpi_overall,
    l.country_macro_risk_index
FROM fact_shipments s
LEFT JOIN dim_location l ON s.country_iso3 = l.country_iso3
GROUP BY s.country_iso3, l.order_country, l.market, l.lpi_overall, l.country_macro_risk_index
ORDER BY late_delivery_pct DESC;

DROP VIEW IF EXISTS vw_inventory_alerts;
CREATE VIEW vw_inventory_alerts AS
SELECT
    product_card_id,
    product_name,
    category_name,
    current_stock,
    safety_stock,
    reorder_point,
    days_of_supply,
    inventory_turnover_ratio,
    stockout_risk_score,
    stock_status,
    recommended_reorder_qty,
    stock_balance_origin
FROM fact_inventory
ORDER BY stockout_risk_score DESC;

DROP VIEW IF EXISTS vw_monthly_trend;
CREATE VIEW vw_monthly_trend AS
SELECT
    order_year_month AS year_month,
    COUNT(*) AS order_count,
    SUM(order_item_quantity) AS total_units,
    ROUND(SUM(procurement_spend), 2) AS total_spend,
    ROUND(AVG(procurement_spend), 2) AS avg_order_value
FROM fact_procurement
GROUP BY order_year_month
ORDER BY order_year_month ASC;
