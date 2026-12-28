-- NEXUS Snowflake Data Warehouse: SILVER Layer (Cleaned & Standardized)
CREATE SCHEMA IF NOT EXISTS NEXUS_DW.SILVER;
USE SCHEMA NEXUS_DW.SILVER;

CREATE OR REPLACE TABLE stg_orders_clean AS
SELECT
    order_id,
    order_item_id,
    CAST(order_date AS DATE) AS date_key,
    TO_CHAR(order_date, 'YYYY-MM') AS year_month,
    shipping_date,
    days_shipping_real,
    days_shipment_scheduled,
    (days_shipping_real - days_shipment_scheduled) AS delivery_delay_days,
    IFF(days_shipping_real <= days_shipment_scheduled, 1, 0) AS is_on_time,
    IFF(days_shipping_real > days_shipment_scheduled, 1, 0) AS is_late_delivery,
    category_id,
    TRIM(category_name) AS category_name,
    TRIM(department_name) AS department_name,
    product_card_id,
    TRIM(product_name) AS product_name,
    order_item_quantity,
    order_item_product_price AS unit_cost_proxy,
    order_item_discount,
    order_item_total AS procurement_spend,
    benefit_per_order,
    TRIM(shipping_mode) AS shipping_mode,
    TRIM(market) AS market,
    TRIM(order_region) AS order_region,
    TRIM(order_country) AS order_country,
    latitude,
    longitude,
    data_origin
FROM NEXUS_DW.BRONZE.raw_dataco_orders
WHERE order_date IS NOT NULL
  AND order_item_quantity > 0
  AND order_item_total >= 0
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_item_id ORDER BY _ingested_at DESC) = 1;
