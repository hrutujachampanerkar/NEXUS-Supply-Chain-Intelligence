"""Exploratory Data Analysis (EDA) summary & visualization generator for NEXUS.

Produces 8 executive-quality PNG charts using NEXUS's calm enterprise palette
and a structured eda_summary.json covering all required analysis dimensions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import EDA_FIGURES_DIR, NEXUS_PALETTE


def _apply_style() -> None:
    sns.set_theme(style="whitegrid")
    plt.rcParams.update(
        {
            "figure.facecolor": NEXUS_PALETTE["card"],
            "axes.facecolor": NEXUS_PALETTE["bg"],
            "axes.edgecolor": NEXUS_PALETTE["border"],
            "axes.labelcolor": NEXUS_PALETTE["text"],
            "xtick.color": NEXUS_PALETTE["text_muted"],
            "ytick.color": NEXUS_PALETTE["text_muted"],
            "text.color": NEXUS_PALETTE["text"],
            "grid.color": NEXUS_PALETTE["border"],
            "grid.alpha": 0.7,
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
        }
    )


def generate_eda_outputs(df: pd.DataFrame, output_dir: Path | None = None) -> Dict[str, Any]:
    """Generate 8 EDA charts and comprehensive summary statistics."""
    out_dir = output_dir or EDA_FIGURES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    _apply_style()

    charts: List[str] = []

    # 1. Supplier Node Performance (Volume vs On-Time %)
    sup_agg = (
        df.groupby("supplier_node_name", as_index=False)
        .agg(
            orders=("order_id", "count"),
            spend=("procurement_spend", "sum"),
            on_time_pct=("is_on_time", "mean"),
            avg_delay=("delivery_delay_days", "mean"),
        )
        .sort_values("spend", ascending=False)
        .head(12)
    )
    sup_agg["on_time_pct"] = (sup_agg["on_time_pct"] * 100).round(2)

    fig, ax = plt.subplots(figsize=(10, 5.5))
    colors = [
        NEXUS_PALETTE["success"] if v >= 60 else NEXUS_PALETTE["warning"] if v >= 45 else NEXUS_PALETTE["critical"]
        for v in sup_agg["on_time_pct"]
    ]
    bars = ax.barh(sup_agg["supplier_node_name"][::-1], sup_agg["on_time_pct"][::-1], color=colors[::-1])
    ax.set_xlabel("On-Time Delivery Rate (%)")
    ax.set_title("Top 12 Fulfillment / Supplier Nodes — On-Time Delivery Performance")
    for bar, val in zip(bars, sup_agg["on_time_pct"][::-1]):
        ax.text(val + 0.8, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontsize=8.5)
    plt.tight_layout()
    p1 = out_dir / "01_supplier_on_time_performance.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    charts.append(str(p1.name))

    # 2. Monthly Procurement Spend & Order Volume Trend
    monthly = (
        df.groupby("order_year_month", as_index=False)
        .agg(
            total_spend=("procurement_spend", "sum"),
            order_count=("order_id", "count"),
            late_rate=("is_late_delivery", "mean"),
        )
        .sort_values("order_year_month")
    )
    fig, ax1 = plt.subplots(figsize=(11, 5))
    ax1.plot(monthly["order_year_month"], monthly["total_spend"], color=NEXUS_PALETTE["primary"], linewidth=2.3, marker="o", markersize=4, label="Procurement Spend")
    ax1.fill_between(monthly["order_year_month"], monthly["total_spend"], alpha=0.18, color=NEXUS_PALETTE["primary"])
    ax1.set_ylabel("Procurement Spend ($)")
    ax1.set_title("Monthly Procurement Spend & Late Delivery Trend")
    ax1.tick_params(axis="x", rotation=45)
    ax2 = ax1.twinx()
    ax2.plot(monthly["order_year_month"], monthly["late_rate"] * 100, color=NEXUS_PALETTE["critical"], linewidth=1.8, linestyle="--", label="Late Delivery %")
    ax2.set_ylabel("Late Delivery Rate (%)")
    ax2.grid(False)
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True)
    plt.tight_layout()
    p2 = out_dir / "02_monthly_spend_and_delay_trend.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    charts.append(str(p2.name))

    # 3. Shipment Delay Distribution
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    delay_counts = df["delay_bucket"].value_counts()
    bucket_order = ["Early", "On Time", "Minor Delay (1-2d)", "Moderate Delay (3-5d)", "Severe Delay (6+d)"]
    ordered_vals = [int(delay_counts.get(b, 0)) for b in bucket_order]
    bucket_colors = [
        NEXUS_PALETTE["info"],
        NEXUS_PALETTE["success"],
        NEXUS_PALETTE["warning"],
        "#C89268",
        NEXUS_PALETTE["critical"],
    ]
    ax.bar(bucket_order, ordered_vals, color=bucket_colors, edgecolor="none")
    ax.set_ylabel("Number of Shipments")
    ax.set_title("Shipment Delivery Delay Distribution")
    ax.tick_params(axis="x", rotation=15)
    plt.tight_layout()
    p3 = out_dir / "03_delivery_delay_distribution.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    charts.append(str(p3.name))

    # 4. Shipping Mode vs Delay Rate & Scheduled/Actual Lead Time
    mode_agg = (
        df.groupby("shipping_mode", as_index=False)
        .agg(
            shipments=("order_id", "count"),
            late_pct=("is_late_delivery", "mean"),
            avg_actual_days=("days_shipping_real", "mean"),
            avg_sched_days=("days_shipment_scheduled", "mean"),
        )
        .sort_values("late_pct", ascending=False)
    )
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(mode_agg["shipping_mode"], mode_agg["late_pct"] * 100, color=NEXUS_PALETTE["secondary"])
    axes[0].set_title("Late Delivery Rate by Shipping Mode")
    axes[0].set_ylabel("Late Rate (%)")
    axes[0].tick_params(axis="x", rotation=15)

    x = np.arange(len(mode_agg))
    w = 0.36
    axes[1].bar(x - w / 2, mode_agg["avg_sched_days"], width=w, label="Scheduled Days", color=NEXUS_PALETTE["primary"])
    axes[1].bar(x + w / 2, mode_agg["avg_actual_days"], width=w, label="Actual Days", color=NEXUS_PALETTE["critical"])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(mode_agg["shipping_mode"], rotation=15)
    axes[1].set_ylabel("Average Days")
    axes[1].set_title("Scheduled vs. Actual Shipping Days")
    axes[1].legend()
    plt.tight_layout()
    p4 = out_dir / "04_shipping_mode_performance.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    charts.append(str(p4.name))

    # 5. Category Procurement Spend Breakdown
    cat_agg = (
        df.groupby("category_name", as_index=False)
        .agg(total_spend=("procurement_spend", "sum"), total_qty=("order_item_quantity", "sum"))
        .sort_values("total_spend", ascending=False)
        .head(12)
    )
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh(cat_agg["category_name"][::-1], cat_agg["total_spend"][::-1], color=NEXUS_PALETTE["primary"])
    ax.set_xlabel("Total Procurement Spend ($)")
    ax.set_title("Top 12 Product Categories by Procurement Spend")
    plt.tight_layout()
    p5 = out_dir / "05_category_spend_breakdown.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    charts.append(str(p5.name))

    # 6. Regional Market Concentration & Late Rate
    reg_col = "market" if "market" in df.columns else "order_region"
    reg_agg = (
        df.groupby(reg_col, as_index=False)
        .agg(
            total_spend=("procurement_spend", "sum"),
            orders=("order_id", "count"),
            late_rate=("is_late_delivery", "mean"),
        )
        .sort_values("total_spend", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.bar(reg_agg[reg_col], reg_agg["total_spend"], color=NEXUS_PALETTE["info"])
    ax.set_ylabel("Total Spend ($)")
    ax.set_title("Regional Market Spend Concentration")
    plt.tight_layout()
    p6 = out_dir / "06_regional_concentration.png"
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    charts.append(str(p6.name))

    # 7. Order Quantity & Value Distribution (Demand Profile)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].hist(df["order_item_quantity"], bins=range(1, int(df["order_item_quantity"].max()) + 2), color=NEXUS_PALETTE["primary"], edgecolor="white", align="left")
    axes[0].set_title("Order Line Quantity Distribution")
    axes[0].set_xlabel("Quantity per Order Line")
    axes[0].set_ylabel("Frequency")
    axes[1].hist(df["procurement_spend"], bins=30, color=NEXUS_PALETTE["secondary"], edgecolor="white")
    axes[1].set_title("Order Line Value Distribution")
    axes[1].set_xlabel("Order Line Total ($)")
    axes[1].set_ylabel("Frequency")
    plt.tight_layout()
    p7 = out_dir / "07_demand_and_order_value_dist.png"
    fig.savefig(p7, dpi=150)
    plt.close(fig)
    charts.append(str(p7.name))

    # 8. Correlation Heatmap (Numeric Operational Indicators)
    corr_cols = [
        c
        for c in [
            "days_shipping_real",
            "days_shipment_scheduled",
            "delivery_delay_days",
            "is_late_delivery",
            "order_item_quantity",
            "procurement_spend",
            "order_item_discount_rate",
            "lpi_overall",
            "country_macro_risk_index",
        ]
        if c in df.columns and df[c].notna().sum() > 10
    ]
    corr_matrix = df[corr_cols].corr().round(2)
    fig, ax = plt.subplots(figsize=(9, 7))
    cmap = sns.diverging_palette(15, 160, as_cmap=True)
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap=cmap, vmin=-1, vmax=1, linewidths=0.5, ax=ax)
    ax.set_title("Operational & Macro Risk Correlation Matrix")
    plt.tight_layout()
    p8 = out_dir / "08_correlation_heatmap.png"
    fig.savefig(p8, dpi=150)
    plt.close(fig)
    charts.append(str(p8.name))

    summary = {
        "total_records": int(len(df)),
        "unique_orders": int(df["order_id"].nunique()) if "order_id" in df.columns else int(len(df)),
        "unique_products": int(df["product_name"].nunique()) if "product_name" in df.columns else 0,
        "unique_categories": int(df["category_name"].nunique()) if "category_name" in df.columns else 0,
        "unique_countries": int(df["order_country"].nunique()) if "order_country" in df.columns else 0,
        "unique_supplier_nodes": int(df["supplier_node_id"].nunique()) if "supplier_node_id" in df.columns else 0,
        "total_procurement_spend": round(float(df["procurement_spend"].sum()), 2),
        "avg_order_value": round(float(df["procurement_spend"].mean()), 2),
        "total_units_ordered": int(df["order_item_quantity"].sum()),
        "on_time_delivery_pct": round(float(df["is_on_time"].mean() * 100), 2),
        "late_delivery_pct": round(float(df["is_late_delivery"].mean() * 100), 2),
        "avg_delivery_delay_days": round(float(df["delivery_delay_days"].mean()), 2),
        "delay_bucket_counts": {k: int(v) for k, v in df["delay_bucket"].value_counts().items()},
        "top_categories_by_spend": cat_agg.head(5).to_dict(orient="records"),
        "regional_breakdown": reg_agg.to_dict(orient="records"),
        "shipping_mode_breakdown": mode_agg.to_dict(orient="records"),
        "charts_generated": charts,
        "data_origin": str(df["data_origin"].iloc[0]) if "data_origin" in df.columns and len(df) else "UNKNOWN",
    }
    return summary
