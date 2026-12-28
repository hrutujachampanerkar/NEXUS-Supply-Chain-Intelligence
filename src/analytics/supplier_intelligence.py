"""Supplier Intelligence Engine for NEXUS.

Calculates a transparent, weighted Supplier Performance Score (0-100),
classifies nodes into performance tiers, computes HHI concentration risk,
and tracks monthly trends. Explicitly documents that derived fulfillment
nodes represent department-market hubs when upstream vendor IDs are absent.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from src.config import PROVENANCE_DERIVED

SCORING_WEIGHTS = {
    "on_time_delivery": 0.35,
    "delay_penalty": 0.20,
    "fulfillment_rate": 0.15,
    "delay_consistency": 0.15,
    "macro_lpi_reliability": 0.15,
}


def classify_supplier_tier(score: float) -> str:
    if score >= 75.0:
        return "High performing"
    if score >= 60.0:
        return "Reliable"
    if score >= 45.0:
        return "Needs monitoring"
    return "High risk"


def _hhi_concentration(shares_pct: pd.Series) -> Tuple[float, str]:
    """Herfindahl-Hirschman Index (0-10,000 scale) from percentage shares (0-100)."""
    hhi = float((shares_pct ** 2).sum())
    if hhi < 1500:
        label = "Unconcentrated (Low Risk)"
    elif hhi <= 2500:
        label = "Moderately Concentrated"
    else:
        label = "Highly Concentrated (High Risk)"
    return round(hhi, 2), label


def compute_supplier_scorecard(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Compute supplier scorecard table, monthly trend table, and executive summary."""
    work = df.copy()
    if "order_status" in work.columns:
        work["is_fulfilled"] = (~work["order_status"].isin(["CANCELED", "SUSPECTED_FRAUD"])).astype(int)
    else:
        work["is_fulfilled"] = 1

    grouped = (
        work.groupby(["supplier_node_id", "supplier_node_name"], as_index=False)
        .agg(
            department=("department_name", "first") if "department_name" in work.columns else ("category_name", "first"),
            primary_market=("market", "first") if "market" in work.columns else ("order_region", "first"),
            countries_served=("order_country", "nunique"),
            order_count=("order_id", "count"),
            units_ordered=("order_item_quantity", "sum"),
            total_spend=("procurement_spend", "sum"),
            avg_order_value=("procurement_spend", "mean"),
            on_time_rate=("is_on_time", "mean"),
            late_rate=("is_late_delivery", "mean"),
            avg_delay_days=("delivery_delay_days", "mean"),
            delay_std_days=("delivery_delay_days", "std"),
            fulfillment_rate=("is_fulfilled", "mean"),
            avg_lpi_overall=("lpi_overall", "mean"),
            avg_country_risk_index=("country_macro_risk_index", "mean"),
        )
    )

    grouped["delay_std_days"] = grouped["delay_std_days"].fillna(0.0)
    total_spend_all = max(float(grouped["total_spend"].sum()), 1e-9)
    total_orders_all = max(int(grouped["order_count"].sum()), 1)

    grouped["spend_share_pct"] = (grouped["total_spend"] / total_spend_all * 100.0).round(2)
    grouped["order_share_pct"] = (grouped["order_count"] / total_orders_all * 100.0).round(2)
    grouped["on_time_delivery_pct"] = (grouped["on_time_rate"] * 100.0).round(2)
    grouped["late_delivery_pct"] = (grouped["late_rate"] * 100.0).round(2)
    grouped["fulfillment_rate_pct"] = (grouped["fulfillment_rate"] * 100.0).round(2)

    # Normalized sub-scores (0-100 scale, transparent & documented)
    s_on_time = grouped["on_time_delivery_pct"].clip(0, 100)
    # 0 avg delay or early -> 100; >= 4 days avg delay -> 0
    s_delay = (100.0 - grouped["avg_delay_days"].clip(lower=0.0) * 25.0).clip(0, 100)
    s_fulfill = grouped["fulfillment_rate_pct"].clip(0, 100)
    # Lower variance = higher reliability (std 0 -> 100; std >= 3.0 -> 0)
    s_consistency = (100.0 - grouped["delay_std_days"].clip(lower=0.0) * 33.33).clip(0, 100)
    # LPI overall 1-5 -> 0-100; fill missing with global neutral 50
    s_lpi = ((grouped["avg_lpi_overall"] - 1.0) / 4.0 * 100.0).fillna(50.0).clip(0, 100)

    grouped["score_on_time"] = s_on_time.round(2)
    grouped["score_delay_penalty"] = s_delay.round(2)
    grouped["score_fulfillment"] = s_fulfill.round(2)
    grouped["score_consistency"] = s_consistency.round(2)
    grouped["score_macro_lpi"] = s_lpi.round(2)

    grouped["performance_score"] = (
        s_on_time * SCORING_WEIGHTS["on_time_delivery"]
        + s_delay * SCORING_WEIGHTS["delay_penalty"]
        + s_fulfill * SCORING_WEIGHTS["fulfillment_rate"]
        + s_consistency * SCORING_WEIGHTS["delay_consistency"]
        + s_lpi * SCORING_WEIGHTS["macro_lpi_reliability"]
    ).round(2)

    grouped["risk_tier"] = grouped["performance_score"].apply(classify_supplier_tier)
    grouped["total_spend"] = grouped["total_spend"].round(2)
    grouped["avg_order_value"] = grouped["avg_order_value"].round(2)
    grouped["avg_delay_days"] = grouped["avg_delay_days"].round(2)
    grouped["delay_std_days"] = grouped["delay_std_days"].round(2)
    grouped["avg_lpi_overall"] = grouped["avg_lpi_overall"].round(2)
    grouped["avg_country_risk_index"] = grouped["avg_country_risk_index"].round(2)
    grouped["provenance"] = PROVENANCE_DERIVED

    scorecard = grouped.sort_values("performance_score", ascending=False).reset_index(drop=True)
    scorecard["rank"] = scorecard.index + 1

    # Monthly trend per supplier node
    monthly = (
        work.groupby(["supplier_node_id", "supplier_node_name", "order_year_month"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            spend=("procurement_spend", "sum"),
            on_time_pct=("is_on_time", lambda s: round(float(s.mean() * 100), 2)),
            avg_delay_days=("delivery_delay_days", lambda s: round(float(s.mean()), 2)),
        )
        .sort_values(["supplier_node_id", "order_year_month"])
    )
    monthly["spend"] = monthly["spend"].round(2)

    hhi_val, hhi_label = _hhi_concentration(scorecard["spend_share_pct"])
    tier_counts = scorecard["risk_tier"].value_counts().to_dict()

    summary = {
        "total_supplier_nodes": int(len(scorecard)),
        "avg_performance_score": round(float(scorecard["performance_score"].mean()), 2),
        "high_performing_count": int(tier_counts.get("High performing", 0)),
        "reliable_count": int(tier_counts.get("Reliable", 0)),
        "needs_monitoring_count": int(tier_counts.get("Needs monitoring", 0)),
        "high_risk_count": int(tier_counts.get("High risk", 0)),
        "top_supplier": scorecard.iloc[0][["supplier_node_id", "supplier_node_name", "performance_score", "on_time_delivery_pct"]].to_dict(),
        "lowest_supplier": scorecard.iloc[-1][["supplier_node_id", "supplier_node_name", "performance_score", "on_time_delivery_pct"]].to_dict(),
        "spend_hhi": hhi_val,
        "spend_concentration_label": hhi_label,
        "scoring_weights": SCORING_WEIGHTS,
        "provenance_note": "Derived fulfillment nodes (Department-Market hubs) tagged DERIVED_ANALYTICAL; does not assert external vendor financial health.",
    }
    return scorecard, monthly, summary
