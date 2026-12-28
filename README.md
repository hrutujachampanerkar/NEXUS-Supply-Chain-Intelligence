# NEXUS — Global Supply Chain & Procurement Intelligence Platform

> **Predict. Monitor. Optimize. Decide.**

An end-to-end enterprise supply chain analytics, predictive risk, data engineering, and decision-support platform featuring automated ETL/ELT, transparent supplier scoring, procurement optimization, inventory safety-stock modeling, leak-free ML delay prediction, chronological demand forecasting, SQLite/PostgreSQL star-schema warehousing (26 verified SQL queries + 6 views), Snowflake Bronze/Silver/Gold DDL, dbt modeling, AWS S3 storage adapter, Power BI (DAX) & Tableau blueprints, and a full **FastAPI + React/TypeScript Control Tower (12 pages)**.

---

## Project Status — All 10 Phases Complete

| Phase | Scope | Status |
| :--- | :--- | :--- |
| **Phase 1** | Dataset research, provenance policy, architecture & repo setup | Complete |
| **Phase 2** | Ingestion, cleaning, validation, feature engineering & 8 EDA charts | Complete |
| **Phase 3** | Supplier Performance Score (0–100), HHI risk & procurement recommendations | Complete |
| **Phase 4** | Inventory turnover, safety stock, ROP, corridors & shipping-mode SLAs | Complete |
| **Phase 5** | ML delay prediction, chronological demand forecasting & stockout risk | Complete |
| **Phase 6** | Local SQLite/PostgreSQL star schema (14 tables, 6 views, 26 SQL queries) & Snowflake DDL | Complete |
| **Phase 7** | dbt project (`staging`/`intermediate`/`marts` + tests), AWS S3 adapter & orchestrator | Complete |
| **Phase 8** | Power BI DAX measure library + 5-page spec & Tableau storyboard guide | Complete |
| **Phase 9** | FastAPI REST API (live ML inference, CSV upload, export) & React 12-page Control Tower | Complete |
| **Phase 10** | Full automated test verification, frontend production build & documentation | Complete |

---

## Architecture Overview

```mermaid
flowchart LR
    Sources["DataCo CSV (CC BY 4.0)\nWorld Bank LPI API (CC BY 4.0)\nSample Quality CSV (CC0)"] --> ETL["Python ETL & Quality\nsrc/ingestion + preprocessing"]
    ETL --> Warehouse["Star Schema Warehouse\nSQLite Local / PostgreSQL\n(14 Tables, 6 Views, 26 SQL)"]
    ETL -. optional .-> Cloud["Snowflake (Bronze/Silver/Gold)\ndbt Project & AWS S3 Adapter"]
    Warehouse --> ML["Predictive Engine\nDelay Classifier (AUC 0.719)\nXGBoost Forecast (MAPE 7.05%)"]
    Warehouse --> API["FastAPI REST Backend\nbackend/app/main.py"]
    ML --> API
    API --> UI["React + TypeScript Control Tower\n12 Pages | Light & Dark Modes"]
    Warehouse --> BI["Power BI (DAX)\nTableau Storyboard"]
```

---

## Verified Metrics (Current Local Run — `SIMULATED_SCENARIO` 3,600 rows + World Bank LPI 2023)

> Drop real `DataCoSupplyChainDataset.csv` into `data/raw/` and run `python -m src.ingestion.orchestrator` to re-run every single stage on real Kaggle records.

- **Procurement Spend:** `$3,135,206.97` across `3,600` orders (`AOV $870.89`, `14,482` units)
- **Supplier Intelligence:** `30` derived hubs | Avg score `61.1/100` | Spend HHI `382.49` (*Unconcentrated*)
- **Estimated Procurement Savings:** `$37,962.39` across 3 data-driven recommendations
- **Delivery Performance:** `44.58%` on-time | `55.42%` late | `1.04 days` average delay | `21` global corridors
- **Inventory (72 SKUs, simulated stock balances):** `$454,581.61` value | `7.4x` avg turnover | `6` Critical Stockout SKUs
- **Shipment Delay Prediction (Chronological 80/20, leak-free):**
  - **Logistic Regression** *(best)*: ROC-AUC `0.7190` | Accuracy `0.6542` | F1 `0.7060`
  - XGBoost: ROC-AUC `0.7180` | Random Forest (XGB-RF): `0.7124` | Decision Tree: `0.6868`
- **Demand Forecasting (Chronological 6M holdout):**
  - **XGBoost Regressor** *(best)*: RMSE `50.09` | MAE `43.14` | **MAPE `7.05%`**
  - Ridge Lag: `8.01%` | Exponential Smoothing: `9.35%` | Moving Average (3M): `10.23%`

---

## How to Run Locally

### 1. Run Full Data + ML + Warehouse Pipeline
```powershell
cd "c:\Users\Hrutuja Champanerkar\Downloads\project\NEXUS-Supply-Chain-Intelligence"
.\.venv\Scripts\python.exe -m src.ingestion.orchestrator
```

### 2. Start FastAPI Backend (`http://127.0.0.1:8000/docs`)
```powershell
.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000
```

### 3. Start React Control Tower (`http://localhost:5173`)
```powershell
cd frontend
npm run dev
```

### 4. Run All Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Strict Data Provenance Policy

Every record and API metric is explicitly tagged as one of:
- `REAL_SOURCE` — DataCo Smart Supply Chain (CC BY 4.0) or World Bank LPI (CC BY 4.0)
- `DERIVED_ANALYTICAL` — Supplier scores, HHI, fulfillment hubs, delay variance
- `SIMULATED_SCENARIO` — Clearly flagged synthetic fallback data or opening stock balances where public sources lack ERP stock-on-hand
- `PREDICTED_VALUE` — ML delay probabilities, forecasts, and stockout risk tiers

---

## Key Limitations

1. DataCo represents outbound order fulfillment rather than raw material vendor POs; derived supplier hubs do not claim external vendor financial health.
2. Public datasets do not contain live warehouse stock-on-hand, carrier telemetry, port congestion, or weather feeds.
3. On Windows workstations with strict Application Control policies, `statsmodels` and `duckdb` compiled DLLs may be blocked; NEXUS uses pure-NumPy Exponential Smoothing, XGBoost/Ridge/Logistic models, and SQLite as verified local equivalents.
