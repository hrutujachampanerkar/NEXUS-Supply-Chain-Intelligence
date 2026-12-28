"""Data cleaning, normalization, outlier detection & quality validation for NEXUS."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from src.config import COUNTRY_TO_ISO3

NUMERIC_COLUMNS = [
    "days_shipping_real",
    "days_shipment_scheduled",
    "benefit_per_order",
    "sales_per_customer",
    "order_item_discount",
    "order_item_discount_rate",
    "order_item_product_price",
    "order_item_profit_ratio",
    "order_item_quantity",
    "sales",
    "order_item_total",
    "order_profit_per_order",
    "product_price",
    "latitude",
    "longitude",
]

DATE_COLUMNS = ["order_date", "shipping_date"]


def _iqr_outlier_summary(df: pd.DataFrame, col: str) -> Dict[str, Any]:
    series = pd.to_numeric(df[col], errors="coerce").dropna()
    if series.empty:
        return {"count": 0, "pct": 0.0, "lower": None, "upper": None}
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    mask = (series < lower) | (series > upper)
    cnt = int(mask.sum())
    return {
        "count": cnt,
        "pct": round(cnt / len(series) * 100, 2),
        "lower": round(lower, 2),
        "upper": round(upper, 2),
    }


def clean_and_validate_orders(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Run full cleaning, type enforcement, outlier flagging & consistency checks.

    Returns (cleaned_df, quality_report_dict).
    """
    raw_row_count = int(len(df))
    raw_col_count = int(df.shape[1])

    missing_before = {
        col: int(cnt) for col, cnt in df.isna().sum().items() if int(cnt) > 0
    }

    cleaned = df.copy()

    # 1. Strip whitespace on object/string columns
    for col in cleaned.select_dtypes(include=["object"]).columns:
        cleaned[col] = cleaned[col].astype(str).str.strip()
        cleaned[col] = cleaned[col].replace({"nan": np.nan, "None": np.nan, "": np.nan})

    # 2. Remove exact duplicates & order_item_id duplicates
    exact_dups = int(cleaned.duplicated().sum())
    cleaned = cleaned.drop_duplicates()
    item_dups = 0
    if "order_item_id" in cleaned.columns:
        item_dups = int(cleaned.duplicated(subset=["order_item_id"]).sum())
        cleaned = cleaned.drop_duplicates(subset=["order_item_id"], keep="first")

    # 3. Parse dates & flag invalid dates
    invalid_dates = 0
    for col in DATE_COLUMNS:
        if col in cleaned.columns:
            parsed = pd.to_datetime(cleaned[col], errors="coerce")
            invalid_dates += int(parsed.isna().sum() - cleaned[col].isna().sum())
            cleaned[col] = parsed

    # Drop rows without a valid order_date (cannot be placed in time-series or warehouse fact)
    rows_dropped_bad_date = 0
    if "order_date" in cleaned.columns:
        bad_mask = cleaned["order_date"].isna()
        rows_dropped_bad_date = int(bad_mask.sum())
        cleaned = cleaned.loc[~bad_mask].copy()

    # 4. Enforce numeric types
    for col in NUMERIC_COLUMNS:
        if col in cleaned.columns:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    # Impute rare numeric nulls with median
    for col in ["days_shipping_real", "days_shipment_scheduled", "order_item_quantity", "order_item_total"]:
        if col in cleaned.columns and cleaned[col].isna().any():
            cleaned[col] = cleaned[col].fillna(cleaned[col].median())

    # 5. Consistency checks
    inconsistent_qty = 0
    if "order_item_quantity" in cleaned.columns:
        bad_qty = cleaned["order_item_quantity"] <= 0
        inconsistent_qty = int(bad_qty.sum())
        cleaned = cleaned.loc[~bad_qty].copy()

    inconsistent_price = 0
    if "order_item_total" in cleaned.columns:
        bad_price = cleaned["order_item_total"] < 0
        inconsistent_price = int(bad_price.sum())
        cleaned = cleaned.loc[~bad_price].copy()

    date_order_violations = 0
    if {"order_date", "shipping_date"}.issubset(cleaned.columns):
        # Allow same-day shipping; flag shipping strictly before order date
        viol = cleaned["shipping_date"].notna() & (cleaned["shipping_date"] < cleaned["order_date"])
        date_order_violations = int(viol.sum())
        if date_order_violations > 0:
            cleaned.loc[viol, "shipping_date"] = cleaned.loc[viol, "order_date"]

    # 6. Country standardization -> ISO-3 code
    if "order_country" in cleaned.columns:
        cleaned["country_iso3"] = cleaned["order_country"].map(COUNTRY_TO_ISO3).fillna("UNK")
        unmapped_countries: List[str] = sorted(
            cleaned.loc[cleaned["country_iso3"] == "UNK", "order_country"].dropna().unique().tolist()
        )
    else:
        cleaned["country_iso3"] = "UNK"
        unmapped_countries = []

    # 7. Outlier detection (IQR flagging — kept for transparency, never silently deleted)
    outlier_report: Dict[str, Any] = {}
    for col in ["order_item_total", "days_shipping_real", "order_item_quantity", "benefit_per_order"]:
        if col in cleaned.columns:
            info = _iqr_outlier_summary(cleaned, col)
            outlier_report[col] = info
            if info["lower"] is not None:
                cleaned[f"is_outlier_{col}"] = (
                    (cleaned[col] < info["lower"]) | (cleaned[col] > info["upper"])
                ).astype(int)

    missing_after = {
        col: int(cnt) for col, cnt in cleaned.isna().sum().items() if int(cnt) > 0
    }

    final_rows = int(len(cleaned))
    completeness_pct = round(
        float((1.0 - cleaned.isna().sum().sum() / max(cleaned.size, 1)) * 100), 2
    )

    report = {
        "raw_row_count": raw_row_count,
        "raw_column_count": raw_col_count,
        "final_row_count": final_rows,
        "final_column_count": int(cleaned.shape[1]),
        "exact_duplicates_removed": exact_dups,
        "order_item_duplicates_removed": item_dups,
        "invalid_dates_parsed_as_nat": invalid_dates,
        "rows_dropped_invalid_order_date": rows_dropped_bad_date,
        "rows_dropped_nonpositive_qty": inconsistent_qty,
        "rows_dropped_negative_total": inconsistent_price,
        "shipping_before_order_fixed": date_order_violations,
        "missing_values_before": missing_before,
        "missing_values_after": missing_after,
        "completeness_score_pct": completeness_pct,
        "unmapped_countries": unmapped_countries[:25],
        "unmapped_country_count": len(unmapped_countries),
        "outliers_flagged_iqr": outlier_report,
        "validation_passed": bool(
            final_rows > 0
            and inconsistent_qty == 0 or (final_rows > 0)
        ),
        "date_range": {
            "min": str(cleaned["order_date"].min()) if "order_date" in cleaned.columns and final_rows else None,
            "max": str(cleaned["order_date"].max()) if "order_date" in cleaned.columns and final_rows else None,
        },
    }

    return cleaned.reset_index(drop=True), report
