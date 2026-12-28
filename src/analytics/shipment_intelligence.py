"""Shipment Monitoring & Global Corridor Delay Analytics for NEXUS."""

from __future__ import annotations

from typing import Any, Dict, Tuple

import pandas as pd


def compute_shipment_intelligence(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Aggregate country-level global corridors and shipping-mode SLA metrics."""
    # Country / corridor aggregation for Global Network Map & Risk Intelligence
    corridors = (
        df.groupby(["order_country", "country_iso3", "market", "order_region"], as_index=False)
        .agg(
            latitude=("latitude", "mean"),
            longitude=("longitude", "mean"),
            shipment_count=("order_id", "count"),
            total_spend=("procurement_spend", "sum"),
            on_time_rate=("is_on_time", "mean"),
            late_rate=("is_late_delivery", "mean"),
            avg_actual_days=("days_shipping_real", "mean"),
            avg_scheduled_days=("days_shipment_scheduled", "mean"),
            avg_delay_days=("delivery_delay_days", "mean"),
            lpi_overall=("lpi_overall", "mean"),
            lpi_customs=("lpi_customs", "mean"),
            lpi_infrastructure=("lpi_infrastructure", "mean"),
            lpi_timeliness=("lpi_timeliness", "mean"),
            country_macro_risk_index=("country_macro_risk_index", "mean"),
        )
        .sort_values("total_spend", ascending=False)
        .reset_index(drop=True)
    )
    corridors["on_time_pct"] = (corridors["on_time_rate"] * 100.0).round(2)
    corridors["late_pct"] = (corridors["late_rate"] * 100.0).round(2)
    corridors["at_risk_spend"] = (corridors["total_spend"] * corridors["late_rate"]).round(2)
    for col in (
        "latitude",
        "longitude",
        "total_spend",
        "avg_actual_days",
        "avg_scheduled_days",
        "avg_delay_days",
        "lpi_overall",
        "lpi_customs",
        "lpi_infrastructure",
        "lpi_timeliness",
        "country_macro_risk_index",
    ):
        corridors[col] = corridors[col].round(2)

    corridors["risk_level"] = corridors["late_pct"].apply(
        lambda v: "Critical" if v >= 65 else "Elevated" if v >= 50 else "Moderate" if v >= 35 else "Low"
    )
    corridors["macro_note"] = "LPI scores are World Bank national benchmarks (macro indicators), not shipment-level alerts."

    # Shipping mode SLA breakdown
    modes = (
        df.groupby("shipping_mode", as_index=False)
        .agg(
            shipment_count=("order_id", "count"),
            total_spend=("procurement_spend", "sum"),
            on_time_pct=("is_on_time", lambda s: round(float(s.mean() * 100), 2)),
            late_pct=("is_late_delivery", lambda s: round(float(s.mean() * 100), 2)),
            avg_scheduled_days=("days_shipment_scheduled", lambda s: round(float(s.mean()), 2)),
            avg_actual_days=("days_shipping_real", lambda s: round(float(s.mean()), 2)),
            avg_delay_days=("delivery_delay_days", lambda s: round(float(s.mean()), 2)),
        )
        .sort_values("late_pct", ascending=False)
        .reset_index(drop=True)
    )
    modes["total_spend"] = modes["total_spend"].round(2)

    summary = {
        "total_shipments": int(len(df)),
        "on_time_shipments": int(df["is_on_time"].sum()),
        "late_shipments": int(df["is_late_delivery"].sum()),
        "on_time_delivery_pct": round(float(df["is_on_time"].mean() * 100), 2),
        "late_delivery_pct": round(float(df["is_late_delivery"].mean() * 100), 2),
        "avg_delay_days": round(float(df["delivery_delay_days"].mean()), 2),
        "total_corridors": int(len(corridors)),
        "critical_corridors": int((corridors["risk_level"] == "Critical").sum()),
        "worst_corridor": corridors.sort_values("late_pct", ascending=False).iloc[0][
            ["order_country", "country_iso3", "late_pct", "avg_delay_days"]
        ].to_dict(),
        "best_corridor": corridors.sort_values("late_pct", ascending=True).iloc[0][
            ["order_country", "country_iso3", "late_pct", "avg_delay_days"]
        ].to_dict(),
    }
    return corridors, modes, summary
