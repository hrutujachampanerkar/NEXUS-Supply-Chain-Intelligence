SELECT
    order_id,
    order_year_month,
    supplier_node_id,
    country_iso3,
    market,
    shipping_mode,
    days_shipment_scheduled,
    days_shipping_real,
    delivery_delay_days,
    is_on_time,
    is_late_delivery,
    delay_bucket
FROM {{ source('nexus_raw', 'orders_clean') }}
