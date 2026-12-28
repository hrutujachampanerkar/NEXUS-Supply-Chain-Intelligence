-- NEXUS Snowflake Data Warehouse: BRONZE Layer (Raw Ingestion)
CREATE DATABASE IF NOT EXISTS NEXUS_DW;
CREATE SCHEMA IF NOT EXISTS NEXUS_DW.BRONZE;
USE SCHEMA NEXUS_DW.BRONZE;

CREATE OR REPLACE STAGE s3_nexus_raw_stage
  URL = 's3://<YOUR-BUCKET>/raw-data/'
  COMMENT = 'External stage pointing to AWS S3 raw-data/ folder';

CREATE OR REPLACE TABLE raw_dataco_orders (
    order_id                  BIGINT,
    order_item_id             BIGINT,
    order_date                TIMESTAMP_NTZ,
    shipping_date             TIMESTAMP_NTZ,
    days_shipping_real        INTEGER,
    days_shipment_scheduled   INTEGER,
    delivery_status           VARCHAR(60),
    late_delivery_risk        SMALLINT,
    category_id               INTEGER,
    category_name             VARCHAR(120),
    department_name           VARCHAR(120),
    product_card_id           INTEGER,
    product_name              VARCHAR(200),
    order_item_quantity       INTEGER,
    order_item_product_price  NUMBER(12,2),
    order_item_discount       NUMBER(12,2),
    order_item_total          NUMBER(14,2),
    benefit_per_order         NUMBER(14,2),
    shipping_mode             VARCHAR(60),
    market                    VARCHAR(80),
    order_region              VARCHAR(100),
    order_country             VARCHAR(100),
    latitude                  FLOAT,
    longitude                 FLOAT,
    data_origin               VARCHAR(40),
    _ingested_at              TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

CREATE OR REPLACE TABLE raw_worldbank_lpi (
    country_iso3                CHAR(3),
    country_name                VARCHAR(100),
    lpi_year                    INTEGER,
    lpi_overall                 NUMBER(4,2),
    lpi_customs                 NUMBER(4,2),
    lpi_infrastructure          NUMBER(4,2),
    lpi_international_shipments NUMBER(4,2),
    lpi_logistics_competence    NUMBER(4,2),
    lpi_tracking_tracing        NUMBER(4,2),
    lpi_timeliness              NUMBER(4,2),
    is_macro_indicator          BOOLEAN DEFAULT TRUE,
    _ingested_at                TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);
