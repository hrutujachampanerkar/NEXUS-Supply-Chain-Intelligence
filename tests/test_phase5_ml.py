"""Automated tests for Phase 5 ML & Forecasting pipelines."""

from __future__ import annotations

import json

import pandas as pd

from src.config import DELAY_TARGET_LEAKAGE_COLS, MODELS_DIR, PROCESSED_DIR, PROVENANCE_PREDICTED


def test_delay_model_has_no_leakage():
    metrics = json.loads((MODELS_DIR / "delay_model_metrics.json").read_text(encoding="utf-8"))
    used = set(metrics["features_used"])
    assert used.isdisjoint(DELAY_TARGET_LEAKAGE_COLS), f"Leakage found: {used & DELAY_TARGET_LEAKAGE_COLS}"
    assert len(metrics["model_comparison"]) == 4
    assert 0.5 <= metrics["best_roc_auc"] <= 1.0
    assert (MODELS_DIR / "delay_prediction_model.joblib").exists()

    preds = pd.read_csv(PROCESSED_DIR / "shipment_delay_predictions.csv")
    assert preds["predicted_delay_probability"].between(0, 1).all()
    assert (preds["provenance"] == PROVENANCE_PREDICTED).all()


def test_demand_forecast_and_intervals():
    metrics = json.loads((MODELS_DIR / "demand_forecast_metrics.json").read_text(encoding="utf-8"))
    assert len(metrics["model_comparison"]) == 4
    assert metrics["best_rmse"] >= 0
    assert metrics["best_mae"] >= 0

    fc = pd.read_csv(PROCESSED_DIR / "demand_forecast.csv")
    future = fc[fc["segment"] == "forecast"]
    assert len(future) == 6
    assert (future["upper_bound"] >= future["forecast_demand_units"]).all()
    assert (future["forecast_demand_units"] >= future["lower_bound"]).all()


def test_stockout_risk_predictions():
    sr = pd.read_csv(PROCESSED_DIR / "stockout_risk_predictions.csv")
    assert len(sr) > 0
    assert set(sr["predicted_stockout_tier"].unique()).issubset({"High Risk", "Medium Risk", "Low Risk"})
    assert (sr["prediction_provenance"] == PROVENANCE_PREDICTED).all()
