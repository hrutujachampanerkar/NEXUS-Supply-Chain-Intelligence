"""Phase 2 end-to-end ETL & EDA pipeline runner."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from src.analytics.eda import generate_eda_outputs
from src.config import PROCESSED_DIR
from src.ingestion.dataco_loader import load_orders_dataset, load_supply_chain_sample
from src.ingestion.worldbank_lpi import fetch_worldbank_lpi
from src.preprocessing.cleaner import clean_and_validate_orders
from src.preprocessing.feature_engineer import engineer_features

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("nexus.phase2")


def run_phase2_pipeline(custom_csv_path: Optional[Path] = None, force_lpi_refresh: bool = False) -> Dict[str, Any]:
    """Execute ingestion -> cleaning -> validation -> feature engineering -> EDA."""
    t0 = time.perf_counter()
    started_at = datetime.now(timezone.utc).isoformat()

    # 1. Ingest orders dataset (real DataCo if present, else clearly labelled sample)
    raw_orders, data_origin, source_path = load_orders_dataset(custom_csv_path=custom_csv_path)
    logger.info("Loaded %d rows from %s (origin=%s)", len(raw_orders), source_path, data_origin)

    # 2. Ingest World Bank LPI macro indicators
    lpi_df = fetch_worldbank_lpi(force_refresh=force_lpi_refresh)
    lpi_source = str(lpi_df["source_note"].iloc[0]) if "source_note" in lpi_df.columns and len(lpi_df) else "unknown"
    lpi_df.to_csv(PROCESSED_DIR / "worldbank_lpi.csv", index=False)

    # 3. Load optional isolated Kaggle supply_chain_data.csv if present
    sc_sample_df, sc_source = load_supply_chain_sample()
    if sc_sample_df is not None:
        sc_sample_df.to_csv(PROCESSED_DIR / "sample_supply_chain_quality.csv", index=False)

    # 4. Clean & validate
    cleaned_orders, dq_report = clean_and_validate_orders(raw_orders)
    dq_report["data_origin"] = data_origin
    dq_report["source_path"] = source_path

    # 5. Engineer features & enrich with macro LPI
    featured_orders = engineer_features(cleaned_orders, lpi_df=lpi_df)
    featured_orders.to_csv(PROCESSED_DIR / "orders_clean.csv", index=False)

    # Save quality report
    dq_path = PROCESSED_DIR / "data_quality_report.json"
    dq_path.write_text(json.dumps(dq_report, indent=2), encoding="utf-8")

    # 6. Generate EDA outputs & visualizations
    eda_summary = generate_eda_outputs(featured_orders, output_dir=PROCESSED_DIR / "eda_figures")
    eda_path = PROCESSED_DIR / "eda_summary.json"
    eda_path.write_text(json.dumps(eda_summary, indent=2), encoding="utf-8")

    elapsed = round(time.perf_counter() - t0, 2)
    run_log = {
        "pipeline_name": "nexus_phase2_etl_eda",
        "status": "SUCCESS",
        "started_at": started_at,
        "duration_seconds": elapsed,
        "data_origin": data_origin,
        "orders_source": source_path,
        "lpi_source": lpi_source,
        "lpi_countries": int(len(lpi_df)),
        "supply_chain_sample_source": sc_source,
        "raw_records": dq_report["raw_row_count"],
        "processed_records": int(len(featured_orders)),
        "failed_or_dropped_records": dq_report["raw_row_count"] - int(len(featured_orders)),
        "completeness_score_pct": dq_report["completeness_score_pct"],
        "eda_charts_generated": len(eda_summary.get("charts_generated", [])),
    }

    log_path = PROCESSED_DIR / "pipeline_run_log.json"
    log_path.write_text(json.dumps(run_log, indent=2), encoding="utf-8")
    logger.info("Phase 2 pipeline finished in %.2fs (%d processed rows)", elapsed, len(featured_orders))
    return run_log


if __name__ == "__main__":
    summary = run_phase2_pipeline()
    print(json.dumps(summary, indent=2))
