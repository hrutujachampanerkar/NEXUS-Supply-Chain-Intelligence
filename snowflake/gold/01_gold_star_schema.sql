-- NEXUS Snowflake Data Warehouse: GOLD Layer (Star Schema & Analytical Marts)
CREATE SCHEMA IF NOT EXISTS NEXUS_DW.GOLD;
USE SCHEMA NEXUS_DW.GOLD;

CREATE OR REPLACE TABLE dim_date AS
SELECT DISTINCT
    date_key,
    YEAR(date_key) AS year,
    QUARTER(date_key) AS quarter,
    MONTH(date_key) AS month,
    year_month,
    DAYOFWEEK(date_key) AS day_of_week,
    IFF(DAYOFWEEK(date_key) IN (0, 6), 1, 0) AS is_weekend
FROM NEXUS_DW.SILVER.stg_orders_clean;

CREATE OR REPLACE TABLE dim_category AS
SELECT DISTINCT category_id, category_name, department_name
FROM NEXUS_DW.SILVER.stg_orders_clean;

CREATE OR REPLACE TABLE dim_product AS
SELECT DISTINCT product_card_id, product_name, category_id, category_name, unit_cost_proxy AS standard_unit_price
FROM NEXUS_DW.SILVER.stg_orders_clean;

CREATE OR REPLACE TABLE fact_procurement AS
SELECT
    order_item_id,
    order_id,
    date_key,
    year_month,
    product_card_id,
    category_id,
    market,
    order_item_quantity,
    unit_cost_proxy,
    order_item_discount,
    procurement_spend,
    benefit_per_order,
    data_origin
FROM NEXUS_DW.SILVER.stg_orders_clean;

CREATE OR REPLACE TABLE fact_shipments AS
SELECT
    order_id,
    date_key,
    year_month,
    market,
    order_country,
    shipping_mode,
    days_shipment_scheduled,
    days_shipping_real,
    delivery_delay_days,
    is_on_time,
    is_late_delivery,
    procurement_spend,
    data_origin
FROM NEXUS_DW.SILVER.stg_orders_clean;
