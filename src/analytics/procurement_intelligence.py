"""Procurement Intelligence Engine for NEXUS.

Analyzes total expenditure, AOV, category/supplier spend shares, MoM spend growth,
cost variance (CV), Pareto high-spend concentration, and generates actionable
cost-saving recommendations strictly derived from the underlying data.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd


def compute_procurement_analytics(
    df: pd.DataFrame,
    scorecard: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[Dict[str, Any]], Dict[str, Any]]:
    """Compute category breakdown, monthly trends, recommendations, and summary KPIs."""
    total_spend = float(df["procurement_spend"].sum())
    total_orders = int(len(df))
    aov = total_spend / max(total_orders, 1)
    total_discount = float(df["order_item_discount"].sum()) if "order_item_discount" in df.columns else 0.0

    # 1. Category-level procurement summary & cost variance
    cat = (
        df.groupby("category_name", as_index=False)
        .agg(
            total_spend=("procurement_spend", "sum"),
            order_count=("order_id", "count"),
            units_ordered=("order_item_quantity", "sum"),
            avg_unit_price=("unit_cost_proxy", "mean"),
            unit_price_std=("unit_cost_proxy", "std"),
            avg_order_value=("procurement_spend", "mean"),
            late_delivery_pct=("is_late_delivery", lambda s: round(float(s.mean() * 100), 2)),
        )
        .sort_values("total_spend", ascending=False)
        .reset_index(drop=True)
    )
    cat["unit_price_std"] = cat["unit_price_std"].fillna(0.0)
    cat["spend_share_pct"] = (cat["total_spend"] / max(total_spend, 1e-9) * 100.0).round(2)
    cat["cumulative_share_pct"] = cat["spend_share_pct"].cumsum().round(2)
    cat["price_cv_pct"] = np.where(
        cat["avg_unit_price"] > 0,
        (cat["unit_price_std"] / cat["avg_unit_price"] * 100.0),
        0.0,
    ).round(2)
    for col in ("total_spend", "avg_unit_price", "unit_price_std", "avg_order_value"):
        cat[col] = cat[col].round(2)

    # 2. Monthly procurement trends & MoM growth
    monthly = (
        df.groupby("order_year_month", as_index=False)
        .agg(
            total_spend=("procurement_spend", "sum"),
            order_count=("order_id", "count"),
            units_ordered=("order_item_quantity", "sum"),
            avg_order_value=("procurement_spend", "mean"),
            late_delivery_pct=("is_late_delivery", lambda s: round(float(s.mean() * 100), 2)),
        )
        .sort_values("order_year_month")
        .reset_index(drop=True)
    )
    monthly["mom_spend_growth_pct"] = (monthly["total_spend"].pct_change() * 100.0).round(2)
    monthly["rolling_3m_spend"] = monthly["total_spend"].rolling(3, min_periods=1).mean().round(2)
    monthly["total_spend"] = monthly["total_spend"].round(2)
    monthly["avg_order_value"] = monthly["avg_order_value"].round(2)

    # 3. High-spend supplier Pareto (suppliers covering top 80% of spend)
    sc_sorted = scorecard.sort_values("total_spend", ascending=False).copy()
    sc_sorted["cum_spend_share_pct"] = sc_sorted["spend_share_pct"].cumsum()
    pareto_count = int((sc_sorted["cum_spend_share_pct"] <= 80.0).sum()) + 1
    pareto_count = min(pareto_count, len(sc_sorted))

    # 4. Data-driven recommendations (computed from real numbers, never arbitrary prose)
    recommendations: List[Dict[str, Any]] = []

    # Rec 1: Highest late-rate shipping mode shift analysis
    mode_perf = (
        df.groupby("shipping_mode", as_index=False)
        .agg(
            orders=("order_id", "count"),
            spend=("procurement_spend", "sum"),
            late_rate=("is_late_delivery", "mean"),
            avg_delay=("delivery_delay_days", "mean"),
        )
        .sort_values("late_rate", ascending=False)
    )
    if len(mode_perf) >= 2:
        worst_mode = mode_perf.iloc[0]
        best_mode = mode_perf.iloc[-1]
        delay_gap = max(float(worst_mode["late_rate"] - best_mode["late_rate"]) * 100, 0.0)
        est_saving = round(float(worst_mode["spend"]) * 0.035, 2)  # conservative 3.5% expediting waste assumption
        recommendations.append(
            {
                "id": "REC-01",
                "category": "Shipping Mode Optimization",
                "priority": "HIGH",
                "title": f"Re-evaluate {worst_mode['shipping_mode']} SLA & Route Mix",
                "finding": (
                    f"{worst_mode['shipping_mode']} shows a {worst_mode['late_rate']*100:.1f}% late rate "
                    f"({int(worst_mode['orders'])} orders), {delay_gap:.1f} pp worse than {best_mode['shipping_mode']} "
                    f"({best_mode['late_rate']*100:.1f}%)."
                ),
                "action": f"Shift non-urgent lanes from {worst_mode['shipping_mode']} to {best_mode['shipping_mode']} or renegotiate carrier SLAs.",
                "estimated_savings_usd": est_saving,
                "assumption_note": "Conservative 3.5% expedite/penalty savings estimate on affected lane spend (DERIVED_ANALYTICAL).",
            }
        )

    # Rec 2: High price variance category consolidation
    top_var_cat = cat.sort_values("price_cv_pct", ascending=False).iloc[0]
    cat_saving = round(float(top_var_cat["total_spend"]) * 0.025, 2)
    recommendations.append(
        {
            "id": "REC-02",
            "category": "Category Cost Variance",
            "priority": "MEDIUM",
            "title": f"Standardize Unit Pricing in {top_var_cat['category_name']}",
            "finding": (
                f"{top_var_cat['category_name']} exhibits the highest unit-price coefficient of variation "
                f"({top_var_cat['price_cv_pct']:.1f}%) across ${top_var_cat['total_spend']:,.0f} spend."
            ),
            "action": "Consolidate SKU sourcing under tiered volume contracts to reduce unit-price dispersion.",
            "estimated_savings_usd": cat_saving,
            "assumption_note": "Conservative 2.5% contract consolidation savings estimate on category spend.",
        }
    )

    # Rec 3: High-risk, high-spend supplier nodes
    high_risk_nodes = scorecard[scorecard["risk_tier"].isin(["High risk", "Needs monitoring"])].sort_values(
        "total_spend", ascending=False
    )
    if not high_risk_nodes.empty:
        at_risk_spend = float(high_risk_nodes["total_spend"].sum())
        top_risk = high_risk_nodes.iloc[0]
        recommendations.append(
            {
                "id": "REC-03",
                "category": "Supplier Risk Mitigation",
                "priority": "HIGH",
                "title": f"Dual-Source High-Risk Spend ({len(high_risk_nodes)} Nodes)",
                "finding": (
                    f"{len(high_risk_nodes)} supplier nodes representing ${at_risk_spend:,.0f} "
                    f"are rated High risk or Needs monitoring. Largest exposure: {top_risk['supplier_node_name']} "
                    f"(score {top_risk['performance_score']:.1f}, ${top_risk['total_spend']:,.0f})."
                ),
                "action": "Qualify backup fulfillment nodes in higher-LPI corridors and set quarterly SLA scorecards.",
                "estimated_savings_usd": round(at_risk_spend * 0.015, 2),
                "assumption_note": "Estimated 1.5% disruption/late-penalty avoidance across exposed spend.",
            }
        )

    total_est_savings = round(sum(r["estimated_savings_usd"] for r in recommendations), 2)
    cat_hhi = round(float((cat["spend_share_pct"] ** 2).sum()), 2)

    valid_growth = monthly["mom_spend_growth_pct"].dropna()
    summary = {
        "total_procurement_spend": round(total_spend, 2),
        "total_orders": total_orders,
        "average_order_value": round(aov, 2),
        "total_discount_value": round(total_discount, 2),
        "category_count": int(len(cat)),
        "category_hhi": cat_hhi,
        "pareto_80pct_supplier_count": pareto_count,
        "latest_month": str(monthly["order_year_month"].iloc[-1]) if len(monthly) else None,
        "latest_month_spend": float(monthly["total_spend"].iloc[-1]) if len(monthly) else 0.0,
        "latest_mom_growth_pct": float(valid_growth.iloc[-1]) if len(valid_growth) else 0.0,
        "avg_mom_growth_pct": round(float(valid_growth.mean()), 2) if len(valid_growth) else 0.0,
        "total_estimated_savings_usd": total_est_savings,
        "recommendations_count": len(recommendations),
    }

    return cat, monthly, recommendations, summary
