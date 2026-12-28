SELECT
    supplier_node_id,
    supplier_node_name,
    order_count,
    total_spend,
    on_time_pct,
    avg_delay_days,
    CASE
        WHEN on_time_pct >= 65 THEN 'Reliable'
        WHEN on_time_pct >= 45 THEN 'Needs monitoring'
        ELSE 'High risk'
    END AS delivery_risk_band
FROM {{ ref('int_supplier_performance') }}
ORDER BY on_time_pct DESC
