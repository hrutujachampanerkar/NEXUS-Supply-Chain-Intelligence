SELECT
    product_card_id,
    product_name,
    category_name,
    current_stock,
    safety_stock,
    reorder_point,
    days_of_supply,
    inventory_turnover_ratio,
    stock_status,
    stock_balance_origin
FROM {{ source('nexus_raw', 'inventory_snapshot') }}
