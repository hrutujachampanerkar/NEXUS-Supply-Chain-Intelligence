"""Chronological Demand Forecasting Pipeline for NEXUS.

Evaluates 4 forecasting methods on a strict chronological holdout window (last 6 months):
1. 3-Month Moving Average
2. Exponential Smoothing (SSE-optimized alpha in pure NumPy)
3. Ridge Lag Regression (lag-1/2/3 + cyclical month encoding)
4. XGBoost Regressor (lag-1/2/3 + cyclical month encoding)

Outputs MAE, RMSE, MAPE, and a 6-month forward forecast with 95% prediction intervals.
Note: Avoids statsmodels/sklearn.ensemble C-extensions that may be blocked by Windows WDAC policies.
"""

from __future__ import annotations

import json
import warnings
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from xgboost import XGBRegressor

from src.config import MODELS_DIR, PROCESSED_DIR, PROVENANCE_PREDICTED, PROVENANCE_REAL

warnings.filterwarnings("ignore")


def _mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true != 0
    if not mask.any():
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100.0)


def _eval_metrics(name: str, y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, Any]:
    return {
        "model_name": name,
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 2),
        "rmse": round(float(root_mean_squared_error(y_true, y_pred)), 2),
        "mape_pct": round(_mape(y_true, y_pred), 2),
    }


def _ses_forecast(train_vals: np.ndarray, horizon: int) -> np.ndarray:
    """Grid-optimized Simple Exponential Smoothing (pure NumPy)."""
    best_alpha = 0.3
    best_sse = float("inf")
    for alpha in np.linspace(0.05, 0.95, 19):
        level = float(train_vals[0])
        sse = 0.0
        for y in train_vals[1:]:
            err = float(y) - level
            sse += err * err
            level = alpha * float(y) + (1.0 - alpha) * level
        if sse < best_sse:
            best_sse = sse
            best_alpha = float(alpha)

    level = float(train_vals[0])
    for y in train_vals[1:]:
        level = best_alpha * float(y) + (1.0 - best_alpha) * level
    return np.repeat(level, horizon)


def _lag_ml_forecast(
    model: Any,
    train_vals: np.ndarray,
    months_train: np.ndarray,
    horizon: int,
    months_future: np.ndarray,
) -> np.ndarray:
    """Lag-1/2/3 + cyclical month recursive multi-step forecaster."""
    if len(train_vals) < 6:
        return np.repeat(float(np.mean(train_vals)), horizon)
    X, y = [], []
    for i in range(3, len(train_vals)):
        m = months_train[i]
        X.append(
            [
                train_vals[i - 1],
                train_vals[i - 2],
                train_vals[i - 3],
                np.sin(2 * np.pi * m / 12),
                np.cos(2 * np.pi * m / 12),
            ]
        )
        y.append(train_vals[i])
    model.fit(np.array(X), np.array(y))

    hist = list(train_vals)
    preds = []
    for step in range(horizon):
        m = months_future[step]
        feat = np.array(
            [
                [
                    hist[-1],
                    hist[-2],
                    hist[-3],
                    np.sin(2 * np.pi * m / 12),
                    np.cos(2 * np.pi * m / 12),
                ]
            ]
        )
        p = float(model.predict(feat)[0])
        preds.append(p)
        hist.append(p)
    return np.array(preds)


def train_and_forecast_demand(
    df: pd.DataFrame,
    test_horizon: int = 6,
    future_horizon: int = 6,
) -> Dict[str, Any]:
    """Run chronological validation and emit 6-month forward forecast with intervals."""
    monthly = (
        df.groupby("order_year_month", as_index=False)
        .agg(
            actual_demand_units=("order_item_quantity", "sum"),
            total_spend=("procurement_spend", "sum"),
            order_count=("order_id", "count"),
        )
        .sort_values("order_year_month")
        .reset_index(drop=True)
    )
    monthly["dt"] = pd.to_datetime(monthly["order_year_month"] + "-01")
    y_all = monthly["actual_demand_units"].astype(float).values
    m_all = monthly["dt"].dt.month.values

    horizon = min(test_horizon, max(2, len(y_all) // 4))
    train_y, test_y = y_all[:-horizon], y_all[-horizon:]
    train_m, test_m = m_all[:-horizon], m_all[-horizon:]

    # 1. Moving Average (3-month recursive)
    ma_preds = []
    ma_hist = list(train_y)
    for _ in range(horizon):
        val = float(np.mean(ma_hist[-3:]))
        ma_preds.append(val)
        ma_hist.append(val)
    ma_preds_arr = np.array(ma_preds)

    # 2. Simple Exponential Smoothing
    ses_preds = _ses_forecast(train_y, horizon)

    # 3. Ridge Lag Regression
    ridge_preds = _lag_ml_forecast(Ridge(alpha=10.0), train_y, train_m, horizon, test_m)

    # 4. XGBoost Regressor
    xgb_preds = _lag_ml_forecast(
        XGBRegressor(n_estimators=80, max_depth=3, learning_rate=0.06, random_state=42),
        train_y,
        train_m,
        horizon,
        test_m,
    )

    val_map = {
        "Moving Average (3M)": ma_preds_arr,
        "Exponential Smoothing": ses_preds,
        "Ridge Lag Regression": ridge_preds,
        "XGBoost Regressor": xgb_preds,
    }

    comparison = [_eval_metrics(name, test_y, preds) for name, preds in val_map.items()]
    comparison.sort(key=lambda x: x["rmse"])
    best_model_name = comparison[0]["model_name"]
    best_rmse = comparison[0]["rmse"]

    # Refit winning model on full history to generate future forecast
    last_dt = monthly["dt"].iloc[-1]
    future_dts = [last_dt + pd.DateOffset(months=i + 1) for i in range(future_horizon)]
    future_labels = [d.strftime("%Y-%m") for d in future_dts]
    future_months = np.array([d.month for d in future_dts])

    if best_model_name == "Moving Average (3M)":
        hist = list(y_all)
        f_vals = []
        for _ in range(future_horizon):
            v = float(np.mean(hist[-3:]))
            f_vals.append(v)
            hist.append(v)
        future_preds = np.array(f_vals)
    elif best_model_name == "Exponential Smoothing":
        future_preds = _ses_forecast(y_all, future_horizon)
    elif best_model_name == "Ridge Lag Regression":
        future_preds = _lag_ml_forecast(Ridge(alpha=10.0), y_all, m_all, future_horizon, future_months)
    else:
        future_preds = _lag_ml_forecast(
            XGBRegressor(n_estimators=80, max_depth=3, learning_rate=0.06, random_state=42),
            y_all,
            m_all,
            future_horizon,
            future_months,
        )

    future_preds = np.maximum(0.0, future_preds)
    ci_half = np.array([1.96 * best_rmse * np.sqrt(1 + i * 0.12) for i in range(future_horizon)])

    records: List[Dict[str, Any]] = []
    for i, row in monthly.iterrows():
        is_test = i >= len(monthly) - horizon
        records.append(
            {
                "year_month": row["order_year_month"],
                "segment": "validation" if is_test else "historical",
                "actual_demand_units": round(float(row["actual_demand_units"]), 1),
                "forecast_demand_units": round(
                    float(val_map[best_model_name][i - (len(monthly) - horizon)]), 1
                )
                if is_test
                else None,
                "lower_bound": None,
                "upper_bound": None,
                "provenance": PROVENANCE_REAL,
            }
        )

    for step, ym in enumerate(future_labels):
        fp = float(future_preds[step])
        records.append(
            {
                "year_month": ym,
                "segment": "forecast",
                "actual_demand_units": None,
                "forecast_demand_units": round(fp, 1),
                "lower_bound": round(max(0.0, fp - float(ci_half[step])), 1),
                "upper_bound": round(fp + float(ci_half[step]), 1),
                "provenance": PROVENANCE_PREDICTED,
            }
        )

    forecast_df = pd.DataFrame(records)
    forecast_df.to_csv(PROCESSED_DIR / "demand_forecast.csv", index=False)

    trailing_avg = float(np.mean(y_all[-6:]))
    forecast_avg = float(np.mean(future_preds))
    demand_growth_factor = round(forecast_avg / max(trailing_avg, 1e-6), 4)

    payload = {
        "task": "Monthly Aggregate Demand Forecasting",
        "split_strategy": f"Chronological holdout (last {horizon} months)",
        "total_months": int(len(monthly)),
        "train_months": int(len(train_y)),
        "test_months": int(horizon),
        "best_model": best_model_name,
        "best_mae": comparison[0]["mae"],
        "best_rmse": comparison[0]["rmse"],
        "best_mape_pct": comparison[0]["mape_pct"],
        "model_comparison": comparison,
        "trailing_6m_avg_units": round(trailing_avg, 1),
        "forecast_6m_avg_units": round(forecast_avg, 1),
        "forecast_growth_factor": demand_growth_factor,
        "future_horizon_months": future_horizon,
        "limitations": (
            "24-month aggregate history limits deep seasonal decomposition; "
            "statsmodels ARIMA C-extension is disabled on WDAC-restricted Windows hosts."
        ),
    }
    (MODELS_DIR / "demand_forecast_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
