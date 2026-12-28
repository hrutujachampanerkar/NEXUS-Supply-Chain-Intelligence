"""Inventory Intelligence & Reorder Optimization Engine for NEXUS.

Combines observed/derived demand & lead-time distributions from orders_clean.csv
with configurable SIMULATED_SCENARIO opening stock levels (because DataCo does
not include warehouse stock-on-hand balances). All assumptions and thresholds
are documented and parameterized.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from src.config import PROVENANCE_SIMULATED


def compute_inventory_intelligence(
    df: pd.DataFrame,
    service_level_z: float = 1.65,  # ~95% cycle service level
    critical_days_threshold: float = 10.0,
    low_stock_days_threshold: float = 20.0,
    excess_days_threshold: float = 90.0,
    seed: int = 42,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Compute SKU-level inventory turnover, safety stock, ROP, stock coverage & alerts."""
    work = df.copy()
    work["order_date"] = pd.to_datetime(work["order_date"])

    span_days = max(int((work["order_date"].max() - work["order_date"].min()).days) + 1, 30)

    # Daily demand per product to measure real variance
    daily = (
        work.groupby(["product_name", "order_date_day"], as_index=False)["order_item_quantity"]
        .sum()
    )
    daily_stats = (
        daily.groupby("product_name", as_index=False)["order_item_quantity"]
        .agg(active_days="count", daily_demand_std="std")
    )
    daily_stats["daily_demand_std"] = daily_stats["daily_demand_std"].fillna(0.5)

    prod = (
        work.groupby(["product_card_id", "product_name", "category_name"], as_index=False)
        .agg(
            total_units_sold=("order_item_quantity", "sum"),
            total_spend=("procurement_spend", "sum"),
            avg_unit_cost=("unit_cost_proxy", "mean"),
            avg_lead_time_days=("days_shipping_real", "mean"),
            lead_time_std_days=("days_shipping_real", "std"),
            late_rate=("is_late_delivery", "mean"),
            order_count=("order_id", "count"),
        )
    )
    prod = prod.merge(daily_stats, on="product_name", how="left")
    prod["lead_time_std_days"] = prod["lead_time_std_days"].fillna(0.5)
    prod["avg_daily_demand"] = (prod["total_units_sold"] / span_days).clip(lower=0.05)

    # Safety stock: z * sqrt(L * sigma_d^2 + d^2 * sigma_L^2)
    prod["safety_stock"] = np.ceil(
        service_level_z
        * np.sqrt(
            prod["avg_lead_time_days"] * (prod["daily_demand_std"] ** 2)
            + (prod["avg_daily_demand"] ** 2) * (prod["lead_time_std_days"] ** 2)
        )
    ).astype(int)

    # Reorder Point (ROP) = mean lead-time demand + safety stock
    prod["reorder_point"] = np.ceil(
        prod["avg_daily_demand"] * prod["avg_lead_time_days"] + prod["safety_stock"]
    ).astype(int)

    # Clearly labelled SIMULATED_SCENARIO stock-on-hand (diverse mix of risk profiles)
    rng = np.random.default_rng(seed)
    coverage_multipliers = rng.choice(
        [0.45, 0.85, 1.3, 2.2, 3.8, 5.5],
        size=len(prod),
        p=[0.12, 0.16, 0.24, 0.24, 0.14, 0.10],
    )
    prod["current_stock"] = np.maximum(
        1,
        np.round(prod["reorder_point"] * coverage_multipliers * 1.4).astype(int),
    )

    prod["avg_inventory"] = ((prod["current_stock"] + prod["safety_stock"]) / 2.0).round(1)
    prod["annualized_demand"] = (prod["avg_daily_demand"] * 365.0).round(1)
    prod["inventory_turnover_ratio"] = np.where(
        prod["avg_inventory"] > 0,
        (prod["annualized_demand"] / prod["avg_inventory"]).round(2),
        0.0,
    )
    prod["days_of_supply"] = (prod["current_stock"] / prod["avg_daily_demand"]).round(1)
    prod["estimated_inventory_value"] = (prod["current_stock"] * prod["avg_unit_cost"]).round(2)

    def _classify(row: pd.Series) -> str:
        if row["current_stock"] <= row["safety_stock"] or row["days_of_supply"] < critical_days_threshold:
            return "Critical Stockout Risk"
        if row["current_stock"] <= row["reorder_point"] or row["days_of_supply"] < low_stock_days_threshold:
            return "Low Stock"
        if row["days_of_supply"] > excess_days_threshold:
            return "Excess Inventory"
        return "Optimal"

    prod["stock_status"] = prod.apply(_classify, axis=1)
    prod["recommended_reorder_qty"] = np.where(
        prod["stock_status"].isin(["Critical Stockout Risk", "Low Stock"]),
        np.maximum(
            1,
            np.ceil((prod["reorder_point"] * 1.6) - prod["current_stock"]).astype(int),
        ),
        0,
    )

    # Stockout risk score (0-100, higher = higher immediate risk)
    ratio = (prod["current_stock"] / np.maximum(prod["reorder_point"], 1)).clip(0, 3.0)
    prod["stockout_risk_score"] = np.clip(
        (1.0 - ratio / 2.0) * 80.0 + prod["late_rate"] * 20.0, 0, 100
    ).round(2)

    prod["avg_unit_cost"] = prod["avg_unit_cost"].round(2)
    prod["avg_daily_demand"] = prod["avg_daily_demand"].round(3)
    prod["daily_demand_std"] = prod["daily_demand_std"].round(3)
    prod["avg_lead_time_days"] = prod["avg_lead_time_days"].round(2)
    prod["lead_time_std_days"] = prod["lead_time_std_days"].round(2)
    prod["late_rate_pct"] = (prod["late_rate"] * 100.0).round(2)
    prod["stock_balance_origin"] = PROVENANCE_SIMULATED

    prod = prod.sort_values("stockout_risk_score", ascending=False).reset_index(drop=True)

    status_counts = prod["stock_status"].value_counts().to_dict()
    summary = {
        "total_skus": int(len(prod)),
        "total_inventory_value": round(float(prod["estimated_inventory_value"].sum()), 2),
        "avg_inventory_turnover": round(float(prod["inventory_turnover_ratio"].mean()), 2),
        "avg_days_of_supply": round(float(prod["days_of_supply"].mean()), 1),
        "critical_stockout_risk_count": int(status_counts.get("Critical Stockout Risk", 0)),
        "low_stock_count": int(status_counts.get("Low Stock", 0)),
        "optimal_count": int(status_counts.get("Optimal", 0)),
        "excess_inventory_count": int(status_counts.get("Excess Inventory", 0)),
        "total_recommended_reorder_units": int(prod["recommended_reorder_qty"].sum()),
        "thresholds": {
            "service_level_z": service_level_z,
            "critical_days_threshold": critical_days_threshold,
            "low_stock_days_threshold": low_stock_days_threshold,
            "excess_days_threshold": excess_days_threshold,
        },
        "provenance_note": (
            "Demand and lead-time stats are derived from orders_clean.csv; opening stock-on-hand balances "
            "are clearly flagged SIMULATED_SCENARIO because DataCo lacks warehouse stock balances."
        ),
    }
    return prod, summary
