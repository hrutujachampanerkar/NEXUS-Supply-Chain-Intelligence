# NEXUS Snowflake Data Warehouse (Optional Cloud Layer)

Three-layer Medallion Star Schema architecture:
- **`BRONZE/`** — Raw ingested CSVs staged from AWS S3 (`raw-data/`).
- **`SILVER/`** — Deduplicated, typed, validated transformations (`QUALIFY ROW_NUMBER()`).
- **`GOLD/`** — Business-ready star schema (`dim_date`, `dim_category`, `dim_product`, `fact_procurement`, `fact_shipments`).

### Local Alternative
When Snowflake credentials are not configured, NEXUS runs the identical logical star schema locally in **SQLite** (`data/processed/nexus_local.db`, populated by `src/ingestion/db_loader.py`) with 26 verified analytical SQL queries in `sql/queries/25_advanced_analytics.sql`.
