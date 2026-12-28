"""End-to-end NEXUS ETL + Analytics + ML + Warehouse Orchestrator."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from src.analytics.run_phase3_analytics import run_phase3_analytics
from src.analytics.run_phase4_analytics import run_phase4_analytics
from src.config import PROCESSED_DIR
from src.ingestion.db_loader import load_local_warehouse
from src.prediction.run_phase5_ml import run_phase5_ml
from src.preprocessing.run_phase2_pipeline import run_phase2_pipeline


def run_full_nexus_pipeline() -> Dict[str, Any]:
    t0 = time.perf_counter()
    started = datetime.now(timezone.utc).isoformat()

    p2 = run_phase2_pipeline()
    p3 = run_phase3_analytics()
    p4 = run_phase4_analytics()
    p5 = run_phase5_ml()
    db_counts = load_local_warehouse()

    record = {
        "run_id": f"RUN-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}",
        "started_at": started,
        "duration_seconds": round(time.perf_counter() - t0, 2),
        "status": "SUCCESS",
        "data_origin": p2["data_origin"],
        "raw_records": p2["raw_records"],
        "processed_records": p2["processed_records"],
        "failed_records": p2["failed_or_dropped_records"],
        "completeness_score_pct": p2["completeness_score_pct"],
        "suppliers_scored": p3["supplier_intelligence"]["total_supplier_nodes"],
        "skus_analyzed": p4["inventory_intelligence"]["total_skus"],
        "best_delay_model": p5["delay_prediction"]["best_model"],
        "best_delay_auc": p5["delay_prediction"]["best_roc_auc"],
        "best_forecast_model": p5["demand_forecasting"]["best_model"],
        "best_forecast_mape_pct": p5["demand_forecasting"]["best_mape_pct"],
        "warehouse_tables_loaded": len(db_counts),
    }

    hist_path = PROCESSED_DIR / "pipeline_history.json"
    history: List[Dict[str, Any]] = []
    if hist_path.exists():
        try:
            history = json.loads(hist_path.read_text(encoding="utf-8"))
        except Exception:
            history = []
    history.insert(0, record)
    hist_path.write_text(json.dumps(history[:25], indent=2), encoding="utf-8")
    return record


if __name__ == "__main__":
    print(json.dumps(run_full_nexus_pipeline(), indent=2))
