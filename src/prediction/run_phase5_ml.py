"""Phase 5 runner: ML Delay Prediction, Demand Forecasting & Stockout Risk."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

import pandas as pd

from src.config import PROCESSED_DIR
from src.forecasting.demand_forecaster import train_and_forecast_demand
from src.prediction.delay_predictor import train_and_evaluate_delay_models
from src.prediction.stockout_risk import compute_stockout_risk_predictions

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("nexus.phase5")


def run_phase5_ml() -> Dict[str, Any]:
    orders_path = PROCESSED_DIR / "orders_clean.csv"
    inv_path = PROCESSED_DIR / "inventory_snapshot.csv"
    if not orders_path.exists() or not inv_path.exists():
        raise FileNotFoundError("Missing Phase 2/4 processed datasets.")

    orders_df = pd.read_csv(orders_path)
    inv_df = pd.read_csv(inv_path)

    delay_report = train_and_evaluate_delay_models(orders_df)
    logger.info("Delay prediction best model: %s (ROC-AUC=%.4f)", delay_report["best_model"], delay_report["best_roc_auc"])

    demand_report = train_and_forecast_demand(orders_df)
    logger.info("Demand forecasting best model: %s (RMSE=%.2f, MAPE=%.2f%%)", demand_report["best_model"], demand_report["best_rmse"], demand_report["best_mape_pct"])

    stockout_report = compute_stockout_risk_predictions(
        inv_df, demand_growth_factor=demand_report["forecast_growth_factor"]
    )
    logger.info("Stockout risk scored: %d High Risk SKUs", stockout_report["high_risk_count"])

    summary = {
        "delay_prediction": delay_report,
        "demand_forecasting": demand_report,
        "stockout_risk": stockout_report,
    }
    (PROCESSED_DIR / "phase5_ml_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(run_phase5_ml(), indent=2))
