SELECT
    s.supplier_node_id,
    s.supplier_node_name,
    COUNT(o.order_id) AS order_count,
    ROUND(SUM(o.procurement_spend), 2) AS total_spend,
    ROUND(AVG(sh.is_on_time) * 100.0, 2) AS on_time_pct,
    ROUND(AVG(sh.delivery_delay_days), 2) AS avg_delay_days
FROM {{ ref('stg_suppliers') }} s
LEFT JOIN {{ ref('stg_orders') }} o ON s.supplier_node_id = o.supplier_node_id
LEFT JOIN {{ ref('stg_shipments') }} sh ON o.order_id = sh.order_id
GROUP BY s.supplier_node_id, s.supplier_node_name
