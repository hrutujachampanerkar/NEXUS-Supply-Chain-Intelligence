# Raw Data Directory

Place real-world public CSV datasets here (raw CSVs are git-ignored):

1. **`DataCoSupplyChainDataset.csv`** (Primary backbone — CC BY 4.0)
   - Source: Kaggle / Mendeley Data — *DataCo Smart Supply Chain for Big Data Analysis*
   - When present, NEXUS automatically ingests it and tags records as `REAL_SOURCE`.
   - When absent, NEXUS generates a clearly labelled `SIMULATED_SCENARIO` test dataset in `data/sample/simulated_dataco_sample.csv` so all pipelines, analytics, ML models, SQL queries, and tests can run end-to-end.

2. **`worldbank_lpi.csv`** (Auto-fetched — CC BY 4.0)
   - Automatically fetched from the public World Bank API v2 (with offline 2023 reference snapshot fallback).

3. **`supply_chain_data.csv`** (Optional isolated quality/cost module — CC0)
   - Source: Kaggle — *Supply Chain Analysis* (100 rows, Harsh Singh)
   - Loaded separately into `sample_supply_chain_quality.csv`; never joined directly to DataCo order rows.
