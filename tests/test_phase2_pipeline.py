"""Automated unit & data quality tests for Phase 2 pipeline."""

from __future__ import annotations

import json

import pandas as pd

from src.config import DELAY_TARGET_LEAKAGE_COLS, PROCESSED_DIR, PROVENANCE_DERIVED, PROVENANCE_SIMULATED
from src.ingestion.dataco_loader import generate_simulated_dataco_sample
from src.ingestion.worldbank_lpi import _build_offline_fallback
from src.preprocessing.cleaner import clean_and_validate_orders
from src.preprocessing.feature_engineer import engineer_features


def test_cleaner_removes_duplicates_and_bad_rows():
    raw = pd.DataFrame(
        [
            {
                "order_id": 1,
                "order_item_id": 10,
                "order_date": "2025-01-10",
                "shipping_date": "2025-01-13",
                "days_shipping_real": 3,
                "days_shipment_scheduled": 2,
                "order_item_quantity": 2,
                "order_item_total": 100.0,
                "order_country": "Germany",
                "category_name": "Cleats",
                "department_name": "Apparel",
                "market": "Europe",
                "shipping_mode": "Second Class",
                "product_name": "Cleats Pro 1",
            },
            # Duplicate order_item_id
            {
                "order_id": 1,
                "order_item_id": 10,
                "order_date": "2025-01-10",
                "shipping_date": "2025-01-13",
                "days_shipping_real": 3,
                "days_shipment_scheduled": 2,
                "order_item_quantity": 2,
                "order_item_total": 100.0,
                "order_country": "Germany",
                "category_name": "Cleats",
                "department_name": "Apparel",
                "market": "Europe",
                "shipping_mode": "Second Class",
                "product_name": "Cleats Pro 1",
            },
            # Invalid negative quantity
            {
                "order_id": 2,
                "order_item_id": 11,
                "order_date": "2025-01-11",
                "shipping_date": "2025-01-12",
                "days_shipping_real": 1,
                "days_shipment_scheduled": 1,
                "order_item_quantity": -3,
                "order_item_total": 50.0,
                "order_country": "Singapore",
                "category_name": "Cleats",
                "department_name": "Apparel",
                "market": "Pacific Asia",
                "shipping_mode": "First Class",
                "product_name": "Cleats Pro 2",
            },
            # Invalid date
            {
                "order_id": 3,
                "order_item_id": 12,
                "order_date": "not-a-date",
                "shipping_date": "2025-01-12",
                "days_shipping_real": 1,
                "days_shipment_scheduled": 1,
                "order_item_quantity": 1,
                "order_item_total": 50.0,
                "order_country": "Brazil",
                "category_name": "Cleats",
                "department_name": "Apparel",
                "market": "LATAM",
                "shipping_mode": "First Class",
                "product_name": "Cleats Pro 3",
            },
        ]
    )

    cleaned, report = clean_and_validate_orders(raw)
    assert len(cleaned) == 1
    assert cleaned["country_iso3"].iloc[0] == "DEU"
    assert report["exact_duplicates_removed"] == 1
    assert report["rows_dropped_nonpositive_qty"] == 1
    assert report["rows_dropped_invalid_order_date"] == 1


def test_feature_engineering_and_lpi_join(tmp_path):
    sample = generate_simulated_dataco_sample(output_path=tmp_path / "sample.csv", n_rows=120, seed=7)
    from src.ingestion.dataco_loader import _normalize_headers

    norm = _normalize_headers(sample)
    cleaned, _ = clean_and_validate_orders(norm)
    lpi = _build_offline_fallback()
    featured = engineer_features(cleaned, lpi_df=lpi)

    assert "delivery_delay_days" in featured.columns
    assert "is_late_delivery" in featured.columns
    assert "lpi_overall" in featured.columns
    assert "country_macro_risk_index" in featured.columns
    assert (featured["supplier_node_provenance"] == PROVENANCE_DERIVED).all()
    assert featured["lpi_overall"].notna().mean() > 0.85
    # Verify target-leakage list actually matches columns in dataset
    overlap = DELAY_TARGET_LEAKAGE_COLS.intersection(set(featured.columns))
    assert "is_late_delivery" in overlap
    assert "delivery_delay_days" in overlap


def test_phase2_artifacts_exist():
    orders_path = PROCESSED_DIR / "orders_clean.csv"
    dq_path = PROCESSED_DIR / "data_quality_report.json"
    eda_path = PROCESSED_DIR / "eda_summary.json"
    log_path = PROCESSED_DIR / "pipeline_run_log.json"

    assert orders_path.exists(), "orders_clean.csv missing"
    assert dq_path.exists(), "data_quality_report.json missing"
    assert eda_path.exists(), "eda_summary.json missing"
    assert log_path.exists(), "pipeline_run_log.json missing"

    eda = json.loads(eda_path.read_text(encoding="utf-8"))
    assert eda["total_records"] > 0
    assert len(eda["charts_generated"]) == 8
    for name in eda["charts_generated"]:
        assert (PROCESSED_DIR / "eda_figures" / name).exists()
    # Ensure provenance is explicitly recorded
    assert eda["data_origin"] in ("REAL_SOURCE", PROVENANCE_SIMULATED)
