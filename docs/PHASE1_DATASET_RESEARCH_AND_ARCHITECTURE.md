# NEXUS — Phase 1: Dataset Research, Integration Strategy & System Architecture

**Status:** Complete (awaiting review & approval before Phase 2)  
**Project:** NEXUS – Global Supply Chain & Procurement Intelligence Platform  
**Tagline:** *Predict. Monitor. Optimize. Decide.*

---

## 1. Real-World Dataset Research & Comparison

| Dataset | Source & Authors | Scale | License | Key Strengths | Key Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DataCo Smart Supply Chain for Big Data Analysis** | Kaggle / Mendeley Data (Constante, Silva, Pereira) | **180,519 rows × 53 cols** (`DataCoSupplyChainDataset.csv`, 2015–2018) + `tokenized_access_logs.csv` + dictionary | **CC BY 4.0** (attribution required) | Transaction-level orders, actual vs. scheduled shipping days, `Delivery Status`, `Late_delivery_risk`, shipping modes, regions, markets, categories, product prices, sales, profit (`Benefit per order`). Ideal for **delay prediction**, **demand forecasting**, and **procurement/order analytics**. | No explicit upstream **supplier entity**, no **stock-on-hand inventory levels**, no **defect/inspection rates**, no separate **freight cost** column. Represents outbound/global order fulfillment rather than raw material POs. |
| **Supply Chain Analysis (`supply_chain_data.csv`)** | Kaggle (Harsh Singh) | **100 rows × 24 cols** | **CC0: Public Domain** | Covers supplier name, location, lead time, stock levels, order quantities, manufacturing costs, shipping carriers, shipping costs, transportation modes, routes, inspection results, defect rates. | **Very small (100 rows)** and simulated fashion/beauty startup data. Unsuitable alone for ML training or multi-year forecasting; best used **separately** for demonstrating quality/defect/manufacturing-cost schema & unit-level supplier scorecard mechanics. |
| **World Bank Logistics Performance Index (LPI)** | World Bank Open Data / DataBank API | Country-level panel (139+ economies, editions 2007–2023) | **CC BY 4.0** | Authoritative country-level macro risk & logistics benchmarks: Overall LPI (`LP.LPI.OVRL.XQ`), Customs, Infrastructure, International Shipments, Logistics Competence, Tracking & Tracing, Timeliness. Free JSON/CSV API, no key required. | **Macro/country-level only**, NOT shipment-level or company-specific. Survey editions are multi-year (2018, 2023), not monthly. Must never be presented as individual shipment disruption facts. |
| **UN Comtrade International Trade Statistics** | UN Comtrade Public API v1 | Macro HS-code bilateral trade flows (`reporterISO`, `partnerISO`, `cmdCode`, `flowCode`, `primaryValue`, `cifvalue`, `fobvalue`, `netWgt`, `transportModeCode`) | **UN Data Terms of Use** (constraints on public bulk re-dissemination) | Real international trade dependency & bilateral corridor exposure by commodity code (HS2/4/6). Free registered tier: 100,000 rows/request, 500 calls/day. | Preview tier capped at **500 rows/request**; registered tier needs a free API key. Macro aggregate trade data, not firm-level orders. |
| **Open Supply Hub (OS Hub)** | Open Supply Hub (`opensupplyhub.org`) | Millions of production locations across 225+ geographies | **Open Data / CC BY-SA 4.0** (platform/docs) | Verified facility registry with permanent 15-char **OS ID**, country, name, address, GPS coordinates, sector/product type, parent company, worker count ranges. Strong for mapping real facility geography. | Contains **facility metadata only** — no order dates, prices, delivery delays, or inventory. Large bulk pulls require custom download requests. |

---

## 2. Recommended Strongest Dataset Combination

**Primary Core (Real Operational Backbone) + Macro Risk Enrichment + Optional Quality Module:**

1. **Primary Transactional Dataset:** **DataCo Smart Supply Chain Dataset** (`DataCoSupplyChainDataset.csv`, CC BY 4.0)
   - Powers: Procurement/order analytics, delivery performance, shipment delay ML classification, chronological demand forecasting, regional/market volume analysis, and SQL/Snowflake/dbt star schema facts.
2. **Primary Global Risk Enrichment:** **World Bank LPI Open Data** (fetched live via World Bank API v2 or cached CSV, CC BY 4.0)
   - Powers: Country-level logistics risk & infrastructure benchmarking joined strictly on standardized **ISO-3 country code** (`Order Country` / `Customer Country` mapped to `iso3`).
3. **Secondary Supplementary Schema (Strictly Isolated / Clearly Labelled):** **Kaggle Supply Chain Analysis** (`supply_chain_data.csv`, CC0)
   - Powers: Demonstrating manufacturing cost, defect rate, inspection results, and SKU-level inventory fields where DataCo lacks them — **stored in its own clearly labelled table/source (`source_dataset = 'kaggle_beauty_sample'`)** and **never falsely joined** to DataCo orders as if they were the same company.
4. **Optional Phase 3+ Trade Corridor Enrichment:** **UN Comtrade Public Preview / Free API** (country-level trade dependency context for the Global Network Map).

> **Strict Provenance & Honesty Policy:** Every analytical table, API response, and dashboard metric will tag its data origin using one of four explicit classifications:
> - `REAL_SOURCE`: Directly ingested from DataCo, World Bank LPI, or UN Comtrade.
> - `DERIVED_ANALYTICAL`: Mathematically computed from real source data (e.g., delay variance, supplier score, rolling demand, MoM spend growth).
> - `SIMULATED_SCENARIO`: Clearly flagged synthetic operational fields added *only* for testing inventory/stockout/reorder UX where the public source lacks stock-on-hand or supplier IDs (never mixed silently with real figures).
> - `PREDICTED_VALUE`: ML model outputs (delay probability, forecasted demand, stockout risk tier).

---

## 3. Available Columns Summary

### A. DataCo Smart Supply Chain (`53 columns`, key fields)
- **Order & Timing:** `Order Id`, `Order Item Id`, `order date (DateOrders)`, `shipping date (DateOrders)`, `Days for shipping (real)`, `Days for shipment (scheduled)`, `Delivery Status`, `Late_delivery_risk`, `Order Status`
- **Product & Category:** `Product Card Id`, `Product Name`, `Product Category Id`, `Category Id`, `Category Name`, `Department Id`, `Department Name`, `Product Price`, `Product Status`
- **Financial & Volume:** `Order Item Quantity`, `Sales`, `Order Item Total`, `Order Item Discount`, `Order Item Discount Rate`, `Order Item Product Price`, `Order Profit Per Order`, `Benefit per order`, `Sales per customer`
- **Logistics & Geography:** `Shipping Mode`, `Market`, `Order Region`, `Order Country`, `Order State`, `Order City`, `Order Zipcode`, `Latitude`, `Longitude`
- **Customer:** `Customer Id`, `Customer Segment`, `Customer City`, `Customer State`, `Customer Country`

### B. World Bank LPI Open Data
- `country_name`, `iso3_code`, `region`, `income_group`, `year`
- `LP.LPI.OVRL.XQ` (Overall 1–5)
- `LP.LPI.CUST.XQ` (Customs 1–5)
- `LP.LPI.INFR.XQ` (Infrastructure 1–5)
- `LP.LPI.ITSH.XQ` (International Shipments 1–5)
- `LP.LPI.LOGC.XQ` (Logistics Competence 1–5)
- `LP.LPI.TRAC.XQ` (Tracking & Tracing 1–5)
- `LP.LPI.TIME.XQ` (Timeliness 1–5)

### C. Kaggle Supply Chain Analysis (`24 columns`, isolated sample module)
- `Product type`, `SKU`, `Price`, `Availability`, `Number of products sold`, `Revenue generated`, `Customer demographics`, `Stock levels`, `Lead times`, `Order quantities`, `Shipping times`, `Shipping carriers`, `Shipping costs`, `Supplier name`, `Location`, `Lead time`, `Production volumes`, `Manufacturing lead time`, `Manufacturing costs`, `Inspection results`, `Defect rates`, `Transportation modes`, `Routes`, `Costs`

---

## 4. Dataset Integration Strategy

Because public datasets do **not** share a single company's ERP keys, integration uses **explicit, honest join boundaries**:

1. **DataCo Core Star Schema:** Normalized into `dim_product`, `dim_category`, `dim_date`, `dim_location`, `dim_supplier` (mapped transparently from DataCo `Department Name` / `Order Country`–`Market` fulfillment nodes when upstream vendor IDs are absent, flagged as `DERIVED_ANALYTICAL`), `fact_procurement` (order line spend & quantities), and `fact_shipments` (shipping mode, scheduled vs. actual days, delay flags).
2. **World Bank LPI Join (Valid Real-World Join):** Left-joined to `dim_location` on standardized **ISO-3 country code** (`country_iso3`) using the **most recent edition ≤ order year** (or latest 2023 edition for current risk monitoring), preserving `lpi_source_year` and `is_macro_indicator = TRUE`.
3. **Inventory & Reorder Scenario Layer (Clearly Labelled):** Since DataCo has no `stock_on_hand` column, inventory metrics and stockout risk are computed in `fact_inventory` by combining **real DataCo demand/lead-time distributions** with **configurable, clearly labelled simulated opening stock / safety stock parameters** (`data_origin = 'SIMULATED_SCENARIO'`).
4. **Kaggle Supply Chain Analysis (`supply_chain_data.csv`):** Loaded into standalone `raw_sample_manufacturing` / `mart_sample_quality_benchmark` tables for quality/defect/carrier cost analysis and CSV-upload demonstration — **no fabricated foreign keys to DataCo**.
5. **Configurable CSV Ingestion:** The ingestion engine accepts arbitrary user-uploaded CSVs with schema mapping validation, column type checking, and data quality profiling.

---

## 5. Identified Data Limitations

1. **No True Upstream Supplier Entity in DataCo:** DataCo captures order fulfillment to customers, not multi-tier raw material vendors. Any supplier-level grouping derived from DataCo must explicitly document that it represents **fulfillment/department-region nodes**, not audited corporate vendor identities.
2. **Historical Date Window (2015–2018):** DataCo spans ~3 years ending in early 2018; it does not reflect post-2020 COVID or Red Sea disruptions.
3. **Data Leakage Hazards in ML:** `Delivery Status`, `Days for shipping (real)`, and `Order Status` directly reveal `Late_delivery_risk`. They **must be excluded** from shipment delay prediction feature sets before training.
4. **No True Stock-on-Hand or Warehouse Balances in DataCo:** Inventory coverage and stockout risk require documented opening-stock assumptions and configurable thresholds.
5. **Macro vs. Micro Granularity:** World Bank LPI scores are perception/tracking-based national averages (1–5) published periodically; they indicate **structural country risk**, not real-time port congestion or individual shipment delays.
6. **Small Size of `supply_chain_data.csv` (100 rows):** Insufficient for statistical generalization or ML training; strictly for supplementary analytics/demo.

---

## 6. System Architecture

```mermaid
flowchart LR
    subgraph Sources["1. Real & Configurable Data Sources"]
        DC["DataCo CSV (CC BY 4.0)"]
        WB["World Bank LPI API (CC BY 4.0)"]
        SC["Supply Chain Sample CSV (CC0)"]
        UP["User CSV Uploads"]
    end

    subgraph Storage["2. Data Lake / Raw Storage"]
        LOCAL["Local data/raw & data/processed"]
        S3["AWS S3 (Optional)\nraw-data / processed-data / model-artifacts"]
    end

    subgraph Pipeline["3. ETL / ELT & Quality Pipeline"]
        ING["Python Ingestion & Validation"]
        CLN["Cleaning, Normalization & Feature Eng."]
        DQ["Data Quality Checks & Run Logs"]
    end

    subgraph Warehouse["4. Database & Data Warehouse"]
        PG["PostgreSQL / Local DuckDB-SQLite fallback\n(25+ SQL Queries & Views)"]
        SF["Snowflake (Optional)\nBronze -> Silver -> Gold Star Schema"]
        DBT["dbt Project\nStaging -> Intermediate -> Marts"]
    end

    subgraph ML["5. ML & Predictive Engine"]
        CLS["Shipment Delay Prediction\n(LogReg / RF / GB / XGBoost)"]
        TS["Demand Forecasting\n(Chronological CV: MA / ETS / ARIMA / RF)"]
        INV["Inventory Stockout Risk\n& Reorder Optimization"]
    end

    subgraph Serving["6. Application & BI Layer"]
        API["FastAPI REST Backend"]
        WEB["React + TypeScript + Vite\nNEXUS Control Tower (12 Pages)"]
        PBI["Power BI (5 Pages + DAX)"]
        TAB["Tableau Storyboard"]
    end

    Sources --> ING --> LOCAL
    LOCAL -. optional .-> S3
    LOCAL --> CLN --> DQ --> PG
    CLN -. optional .-> SF --> DBT
    PG --> ML --> API
    PG --> API
    ML --> LOCAL
    API --> WEB
    PG --> PBI
    LOCAL --> TAB
```

### Warehouse Star Schema (Bronze → Silver → Gold)
- **Bronze:** `raw_dataco_orders`, `raw_worldbank_lpi`, `raw_sample_supply_chain`, `raw_csv_uploads`
- **Silver:** `stg_suppliers`, `stg_products`, `stg_orders`, `stg_shipments`, `stg_inventory`, `stg_locations`
- **Gold (Star Schema):**
  - Dimensions: `dim_supplier`, `dim_product`, `dim_category`, `dim_warehouse`, `dim_date`, `dim_location`
  - Facts: `fact_procurement`, `fact_shipments`, `fact_inventory`, `fact_demand_forecast`
  - Marts: `mart_supplier_scorecard`, `mart_procurement_overview`, `mart_inventory_risk`, `mart_supply_chain_performance`

---

## 7. Dependencies & Local Environment Audit

### Currently Detected on This Machine
- **Python:** `3.11.9` (installed)
- **Node.js:** `v26.15.1` (installed)
- **npm:** `11.21.3` (installed)
- **Git:** `2.56.0.windows.2` (installed)
- **Not yet on PATH:** `psql` (PostgreSQL), `docker`, `dbt`

### Python Dependencies (see `requirements.txt`)
- **Data & EDA:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `openpyxl`, `requests`, `pyarrow`
- **ML & Forecasting:** `scikit-learn`, `xgboost`, `statsmodels`, `joblib`
- **Database & SQL:** `sqlalchemy`, `psycopg2-binary`, `duckdb` (zero-install local analytical fallback)
- **Backend API:** `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `python-multipart`
- **Quality & Testing:** `pytest`, `httpx`
- **Optional Cloud / dbt:** `boto3` (AWS S3), `snowflake-connector-python` (Snowflake), `dbt-core` / `dbt-postgres`

### Frontend Dependencies (Planned for Phase 9 — NOT installed yet)
- `react`, `react-dom`, `typescript`, `vite`, `react-router-dom`, `recharts`, `lucide-react`, `leaflet` / `react-leaflet` (global map), `axios` (or native fetch).

---

## 8. Local vs. External Account Services Matrix

| Service / Tool | Required? | External Account Needed? | Free Local Alternative |
| :--- | :--- | :--- | :--- |
| **DataCo Dataset** | Core | Kaggle free account (or Mendeley direct download) | Place CSV in `data/raw/` (plus `data/sample/` subset for quick tests) |
| **World Bank LPI API** | Core | **No** (public open API) | Cached JSON/CSV in `data/raw/` |
| **UN Comtrade API** | Optional | Free account for >500 rows/call | Preview endpoint (≤500 rows, no key) |
| **PostgreSQL** | Primary DB | No (local install or Docker) | **SQLite / DuckDB** local DB file with identical SQL schema support |
| **Snowflake** | Optional Cloud DW | Yes (30-day free trial) | Local **DuckDB** running the exact Bronze/Silver/Gold star-schema SQL |
| **dbt** | Optional Modeling | No (`dbt-core` is open source) | Install `dbt-duckdb` or `dbt-postgres` locally |
| **AWS S3** | Optional Cloud Storage | Yes (AWS account + IAM keys) | Local filesystem adapter mirroring `raw-data/`, `processed-data/`, `analytics-outputs/`, `model-artifacts/` |
| **Power BI Desktop** | BI Layer | Free Windows desktop app | Exported star-schema CSVs + DAX script library ready to import |
| **Tableau Public** | BI Layer | Free account to publish | Exported CSV data extracts + storyboard build guide |

---

## 9. Phase 1 Implementation Checklist

- [x] Research suitable real-world public supply chain datasets (DataCo, Kaggle Supply Chain, World Bank LPI, UN Comtrade, Open Supply Hub).
- [x] Compare dataset quality, scale, licensing, and availability.
- [x] Recommend strongest primary + enrichment dataset combination with strict provenance tagging.
- [x] Document available columns for each recommended dataset.
- [x] Define honest dataset integration boundaries (no fabricated cross-company joins).
- [x] Identify and document data limitations & ML leakage risks.
- [x] Design end-to-end system architecture & Bronze/Silver/Gold star schema.
- [x] Create `NEXUS-Supply-Chain-Intelligence/` repository folder structure.
- [x] Audit local runtime environment (`Python 3.11.9`, `Node v26.15.1`, `npm 11.21.3`, `Git 2.56.0`).
- [x] Create `requirements.txt`, `.env.example`, `.gitignore`, and `README.md`.
- [x] Map all external accounts vs. zero-cost local alternatives.
- [ ] **Gate:** User review & approval of Phase 1 before starting **Phase 2 (Data Engineering & EDA)**.
