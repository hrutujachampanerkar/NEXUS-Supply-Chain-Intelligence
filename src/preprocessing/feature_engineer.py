"""Feature engineering & macro risk enrichment for NEXUS.

Explicitly separates:
- Derived operational features (DERIVED_ANALYTICAL)
- Macro country indicators from World Bank LPI (REAL_SOURCE, is_macro_indicator=True)
- Never mixes target-leaking columns into ML-ready feature lists.
"""

from __future__ import annotations

import pandas as pd
import numpy as np

from src.config import PROVENANCE_DERIVED


def _bucket_delay(days: float) -> str:
    if days < 0:
        return "Early"
    if days == 0:
        return "On Time"
    if days <= 2:
        return "Minor Delay (1-2d)"
    if days <= 5:
        return "Moderate Delay (3-5d)"
    return "Severe Delay (6+d)"


def engineer_features(orders_df: pd.DataFrame, lpi_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Create analytical, temporal, supplier-node, and macro-risk features."""
    df = orders_df.copy()

    # 1. Delivery performance & delay target
    df["delivery_delay_days"] = (
        df["days_shipping_real"] - df["days_shipment_scheduled"]
    ).astype(float)

    if "late_delivery_risk" in df.columns:
        df["is_late_delivery"] = (
            pd.to_numeric(df["late_delivery_risk"], errors="coerce")
            .fillna((df["delivery_delay_days"] > 0).astype(int))
            .astype(int)
        )
    else:
        df["is_late_delivery"] = (df["delivery_delay_days"] > 0).astype(int)

    df["is_on_time"] = (df["delivery_delay_days"] <= 0).astype(int)
    df["delay_bucket"] = df["delivery_delay_days"].apply(_bucket_delay)

    # 2. Temporal features (safe for ML & time-series aggregation)
    dt = pd.to_datetime(df["order_date"])
    df["order_year"] = dt.dt.year.astype(int)
    df["order_month"] = dt.dt.month.astype(int)
    df["order_quarter"] = dt.dt.quarter.astype(int)
    df["order_day_of_week"] = dt.dt.dayofweek.astype(int)
    df["is_weekend_order"] = (df["order_day_of_week"] >= 5).astype(int)
    df["order_year_month"] = dt.dt.to_period("M").astype(str)
    df["order_date_day"] = dt.dt.date.astype(str)

    # 3. Derived fulfillment / supplier node (honestly tagged as DERIVED_ANALYTICAL)
    dept_col = "department_name" if "department_name" in df.columns else "category_name"
    market_col = "market" if "market" in df.columns else "order_region"
    df["supplier_node_name"] = (
        df[dept_col].fillna("General").astype(str)
        + " – "
        + df[market_col].fillna("Global").astype(str)
        + " Hub"
    )
    codes = pd.Series(pd.factorize(df["supplier_node_name"], sort=True)[0] + 1, index=df.index)
    df["supplier_node_id"] = "SUP-" + codes.astype(str).str.zfill(3)
    df["supplier_node_provenance"] = PROVENANCE_DERIVED

    # 4. Financial / procurement metrics
    if "order_item_total" in df.columns:
        df["procurement_spend"] = df["order_item_total"].astype(float)
    elif "sales" in df.columns:
        df["procurement_spend"] = df["sales"].astype(float)
    else:
        df["procurement_spend"] = 0.0

    if "order_item_product_price" in df.columns:
        df["unit_cost_proxy"] = df["order_item_product_price"].astype(float)
    elif "product_price" in df.columns:
        df["unit_cost_proxy"] = df["product_price"].astype(float)
    else:
        df["unit_cost_proxy"] = np.where(
            df["order_item_quantity"] > 0,
            df["procurement_spend"] / df["order_item_quantity"],
            0.0,
        )

    # 5. Join World Bank LPI macro indicators strictly on country_iso3
    if lpi_df is not None and not lpi_df.empty and "country_iso3" in df.columns:
        keep_cols = [
            c
            for c in [
                "country_iso3",
                "lpi_year",
                "lpi_overall",
                "lpi_customs",
                "lpi_infrastructure",
                "lpi_international_shipments",
                "lpi_logistics_competence",
                "lpi_tracking_tracing",
                "lpi_timeliness",
                "is_macro_indicator",
            ]
            if c in lpi_df.columns
        ]
        lpi_dedup = lpi_df[keep_cols].drop_duplicates(subset=["country_iso3"], keep="last")
        df = df.merge(lpi_dedup, on="country_iso3", how="left")
        # Derived country risk index (0–100, higher = higher structural macro risk)
        df["country_macro_risk_index"] = np.where(
            df["lpi_overall"].notna(),
            ((5.0 - df["lpi_overall"]) / 4.0 * 100.0).round(2),
            np.nan,
        )
    else:
        df["lpi_overall"] = np.nan
        df["country_macro_risk_index"] = np.nan
        df["is_macro_indicator"] = False

    return df
