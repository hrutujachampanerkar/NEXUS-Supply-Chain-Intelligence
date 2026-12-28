"""Database loader for NEXUS star-schema warehouse.

Populates PostgreSQL when DATABASE_MODE=postgres, or local SQLite
(data/processed/nexus_local.db) by default so all SQL analytics,
views, FastAPI endpoints, and tests run locally with zero external setup.
"""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Dict

import pandas as pd

from src.config import PROCESSED_DIR

logger = logging.getLogger("nexus.db_loader")

DEFAULT_SQLITE_PATH = PROCESSED_DIR / "nexus_local.db"


def load_local_warehouse(db_path: Path | None = None) -> Dict[str, int]:
    """Load processed Phase 2-5 CSVs into a normalized star-schema SQLite DB."""
    target = db_path or DEFAULT_SQLITE_PATH
    orders = pd.read_csv(PROCESSED_DIR / "orders_clean.csv")
    scorecard = pd.read_csv(PROCESSED_DIR / "supplier_scorecard.csv")
    inventory = pd.read_csv(PROCESSED_DIR / "inventory_snapshot.csv")
    corridors = pd.read_csv(PROCESSED_DIR / "shipment_corridors.csv")
    forecast = pd.read_csv(PROCESSED_DIR / "demand_forecast.csv")
    lpi = pd.read_csv(PROCESSED_DIR / "worldbank_lpi.csv")
    delay_preds = pd.read_csv(PROCESSED_DIR / "shipment_delay_predictions.csv")
    stockout = pd.read_csv(PROCESSED_DIR / "stockout_risk_predictions.csv")

    # Dimensions
    dim_category = (
        orders[["category_id", "category_name"]]
        .drop_duplicates(subset=["category_name"])
        .reset_index(drop=True)
    )
    dim_category["department_name"] = (
        orders.groupby("category_name")["department_name"].first().reindex(dim_category["category_name"]).values
        if "department_name" in orders.columns
        else "General"
    )

    dim_product = (
        orders[["product_card_id", "product_name", "category_id", "category_name", "unit_cost_proxy"]]
        .drop_duplicates(subset=["product_card_id"])
        .rename(columns={"unit_cost_proxy": "standard_unit_price"})
        .reset_index(drop=True)
    )

    dim_supplier = scorecard[
        [
            "supplier_node_id",
            "supplier_node_name",
            "department",
            "primary_market",
            "countries_served",
            "provenance",
        ]
    ].copy()

    dim_location = corridors[
        [
            "country_iso3",
            "order_country",
            "market",
            "order_region",
            "latitude",
            "longitude",
            "lpi_overall",
            "lpi_customs",
            "lpi_infrastructure",
            "lpi_timeliness",
            "country_macro_risk_index",
        ]
    ].drop_duplicates(subset=["country_iso3"]).reset_index(drop=True)

    dim_warehouse = pd.DataFrame(
        [
            ("WH-USCA", "North America Fulfillment Center", "USCA", "USA", 39.83, -98.58),
            ("WH-EU", "Rotterdam European Hub", "Europe", "NLD", 51.92, 4.48),
            ("WH-APAC", "Singapore Asia-Pacific Hub", "Pacific Asia", "SGP", 1.35, 103.82),
            ("WH-LATAM", "Panama LATAM Distribution Hub", "LATAM", "PAN", 8.98, -79.52),
            ("WH-AF", "Johannesburg Africa Hub", "Africa", "ZAF", -26.20, 28.04),
        ],
        columns=["warehouse_id", "warehouse_name", "market", "country_iso3", "latitude", "longitude"],
    )

    dt_series = pd.to_datetime(orders["order_date"])
    dim_date = (
        pd.DataFrame(
            {
                "date_key": dt_series.dt.strftime("%Y-%m-%d"),
                "year": dt_series.dt.year,
                "quarter": dt_series.dt.quarter,
                "month": dt_series.dt.month,
                "year_month": dt_series.dt.to_period("M").astype(str),
                "day_of_week": dt_series.dt.day_of_week,
                "is_weekend": (dt_series.dt.day_of_week >= 5).astype(int),
            }
        )
        .drop_duplicates(subset=["date_key"])
        .sort_values("date_key")
        .reset_index(drop=True)
    )

    # Facts
    fact_procurement = orders[
        [
            "order_item_id",
            "order_id",
            "order_date_day",
            "order_year_month",
            "supplier_node_id",
            "product_card_id",
            "category_id",
            "country_iso3",
            "market",
            "order_item_quantity",
            "unit_cost_proxy",
            "order_item_discount",
            "procurement_spend",
            "benefit_per_order",
            "data_origin",
        ]
    ].rename(columns={"order_date_day": "date_key"})

    fact_shipments = orders[
        [
            "order_id",
            "order_date_day",
            "order_year_month",
            "supplier_node_id",
            "country_iso3",
            "market",
            "shipping_mode",
            "days_shipment_scheduled",
            "days_shipping_real",
            "delivery_delay_days",
            "is_on_time",
            "is_late_delivery",
            "delay_bucket",
            "procurement_spend",
            "data_origin",
        ]
    ].rename(columns={"order_date_day": "date_key"})

    fact_inventory = inventory.copy()
    fact_demand_forecast = forecast.copy()

    tables = {
        "dim_category": dim_category,
        "dim_product": dim_product,
        "dim_supplier": dim_supplier,
        "dim_location": dim_location,
        "dim_warehouse": dim_warehouse,
        "dim_date": dim_date,
        "fact_procurement": fact_procurement,
        "fact_shipments": fact_shipments,
        "fact_inventory": fact_inventory,
        "fact_demand_forecast": fact_demand_forecast,
        "supplier_performance": scorecard,
        "worldbank_lpi": lpi,
        "shipment_delay_predictions": delay_preds,
        "stockout_risk_predictions": stockout,
    }

    counts: Dict[str, int] = {}
    with sqlite3.connect(target) as conn:
        for name, frame in tables.items():
            frame.to_sql(name, conn, if_exists="replace", index=False)
            counts[name] = int(len(frame))

        # Apply reusable SQL views
        views_sql = Path("sql/views/01_business_views.sql")
        if not views_sql.exists():
            views_sql = PROCESSED_DIR.parent.parent / "sql" / "views" / "01_business_views.sql"
        if views_sql.exists():
            conn.executescript(views_sql.read_text(encoding="utf-8"))

    logger.info("Loaded %d tables into %s", len(counts), target)
    return counts


if __name__ == "__main__":
    import json

    logging.basicConfig(level=logging.INFO)
    print(json.dumps(load_local_warehouse(), indent=2))
