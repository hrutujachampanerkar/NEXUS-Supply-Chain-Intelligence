SELECT
    order_item_id,
    order_id,
    CAST(order_date AS DATE) AS order_date,
    order_year_month,
    supplier_node_id,
    product_card_id,
    category_id,
    country_iso3,
    market,
    order_item_quantity,
    procurement_spend,
    data_origin
FROM {{ source('nexus_raw', 'orders_clean') }}
WHERE order_date IS NOT NULL
  AND order_item_quantity > 0
