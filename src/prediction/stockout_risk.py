"""Forecast-adjusted Inventory Stockout Risk scoring module."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd

from src.config import PROCESSED_DIR, PROVENANCE_PREDICTED


def compute_stockout_risk_predictions(
    inventory_df: pd.DataFrame,
    demand_growth_factor: float = 1.0,
) -> Dict[str, Any]:
    """Adjust SKU daily demand using the winning forecast growth factor and score stockout risk."""
    work = inventory_df.copy()
    work["forecast_adjusted_daily_demand"] = (
        work["avg_daily_demand"] * max(demand_growth_factor, 0.5)
    ).round(3)
    work["estimated_coverage_days_adj"] = (
        work["current_stock"] / np.maximum(work["forecast_adjusted_daily_demand"], 0.01)
    ).round(1)
    work["lead_time_gap_days"] = (
        work["estimated_coverage_days_adj"] - work["avg_lead_time_days"]
    ).round(1)

    def _tier(row: pd.Series) -> str:
        if row["estimated_coverage_days_adj"] <= row["avg_lead_time_days"] * 1.5 or row["current_stock"] <= row["safety_stock"]:
            return "High Risk"
        if row["estimated_coverage_days_adj"] <= row["avg_lead_time_days"] * 3.0 or row["current_stock"] <= row["reorder_point"]:
            return "Medium Risk"
        return "Low Risk"

    work["predicted_stockout_tier"] = work.apply(_tier, axis=1)
    work["recommended_reorder_qty_adj"] = np.where(
        work["predicted_stockout_tier"].isin(["High Risk", "Medium Risk"]),
        np.maximum(
            1,
            np.ceil((work["reorder_point"] * 1.65 * max(demand_growth_factor, 1.0)) - work["current_stock"]).astype(int),
        ),
        0,
    )
    work["prediction_provenance"] = PROVENANCE_PREDICTED

    work = work.sort_values("estimated_coverage_days_adj", ascending=True).reset_index(drop=True)
    work.to_csv(PROCESSED_DIR / "stockout_risk_predictions.csv", index=False)

    tier_counts = work["predicted_stockout_tier"].value_counts().to_dict()
    return {
        "total_skus_scored": int(len(work)),
        "demand_growth_factor_applied": demand_growth_factor,
        "high_risk_count": int(tier_counts.get("High Risk", 0)),
        "medium_risk_count": int(tier_counts.get("Medium Risk", 0)),
        "low_risk_count": int(tier_counts.get("Low Risk", 0)),
        "total_adjusted_reorder_units": int(work["recommended_reorder_qty_adj"].sum()),
    }
