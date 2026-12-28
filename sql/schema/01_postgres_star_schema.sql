-- NEXUS PostgreSQL Star-Schema DDL
-- Compatible with PostgreSQL 14+

CREATE TABLE IF NOT EXISTS dim_category (
    category_id        INTEGER PRIMARY KEY,
    category_name      VARCHAR(120) NOT NULL UNIQUE,
    department_name    VARCHAR(120)
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_card_id      INTEGER PRIMARY KEY,
    product_name         VARCHAR(200) NOT NULL,
    category_id          INTEGER REFERENCES dim_category(category_id),
    category_name        VARCHAR(120),
    standard_unit_price  NUMERIC(12,2)
);

CREATE TABLE IF NOT EXISTS dim_supplier (
    supplier_node_id     VARCHAR(20) PRIMARY KEY,
    supplier_node_name   VARCHAR(160) NOT NULL,
    department           VARCHAR(120),
    primary_market       VARCHAR(80),
    countries_served     INTEGER,
    provenance           VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_location (
    country_iso3              CHAR(3) PRIMARY KEY,
    order_country             VARCHAR(100) NOT NULL,
    market                    VARCHAR(80),
    order_region              VARCHAR(100),
    latitude                  NUMERIC(9,4),
    longitude                 NUMERIC(9,4),
    lpi_overall               NUMERIC(4,2),
    lpi_customs               NUMERIC(4,2),
    lpi_infrastructure        NUMERIC(4,2),
    lpi_timeliness            NUMERIC(4,2),
    country_macro_risk_index  NUMERIC(5,2)
);

CREATE TABLE IF NOT EXISTS dim_warehouse (
    warehouse_id     VARCHAR(20) PRIMARY KEY,
    warehouse_name   VARCHAR(160) NOT NULL,
    market           VARCHAR(80),
    country_iso3     CHAR(3) REFERENCES dim_location(country_iso3),
    latitude         NUMERIC(9,4),
    longitude        NUMERIC(9,4)
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_key      DATE PRIMARY KEY,
    year          INTEGER NOT NULL,
    quarter       INTEGER NOT NULL,
    month         INTEGER NOT NULL,
    year_month    CHAR(7) NOT NULL,
    day_of_week   INTEGER NOT NULL,
    is_weekend    SMALLINT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_procurement (
    order_item_id        BIGINT PRIMARY KEY,
    order_id             BIGINT NOT NULL,
    date_key             DATE REFERENCES dim_date(date_key),
    year_month           CHAR(7) NOT NULL,
    supplier_node_id     VARCHAR(20) REFERENCES dim_supplier(supplier_node_id),
    product_card_id      INTEGER REFERENCES dim_product(product_card_id),
    category_id          INTEGER REFERENCES dim_category(category_id),
    country_iso3         CHAR(3) REFERENCES dim_location(country_iso3),
    market               VARCHAR(80),
    order_item_quantity  INTEGER NOT NULL,
    unit_cost_proxy      NUMERIC(12,2),
    order_item_discount  NUMERIC(12,2),
    procurement_spend    NUMERIC(14,2) NOT NULL,
    benefit_per_order    NUMERIC(14,2),
    data_origin          VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_shipments (
    order_id                 BIGINT PRIMARY KEY,
    date_key                 DATE REFERENCES dim_date(date_key),
    year_month               CHAR(7) NOT NULL,
    supplier_node_id         VARCHAR(20) REFERENCES dim_supplier(supplier_node_id),
    country_iso3             CHAR(3) REFERENCES dim_location(country_iso3),
    market                   VARCHAR(80),
    shipping_mode            VARCHAR(60) NOT NULL,
    days_shipment_scheduled  NUMERIC(6,2),
    days_shipping_real       NUMERIC(6,2),
    delivery_delay_days      NUMERIC(6,2),
    is_on_time               SMALLINT,
    is_late_delivery         SMALLINT,
    delay_bucket             VARCHAR(40),
    procurement_spend        NUMERIC(14,2),
    data_origin              VARCHAR(40) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_proc_month ON fact_procurement(year_month);
CREATE INDEX IF NOT EXISTS idx_proc_supplier ON fact_procurement(supplier_node_id);
CREATE INDEX IF NOT EXISTS idx_ship_country ON fact_shipments(country_iso3);
CREATE INDEX IF NOT EXISTS idx_ship_mode ON fact_shipments(shipping_mode);
