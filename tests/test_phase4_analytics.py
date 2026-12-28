"""Automated tests for Phase 4 Inventory & Shipment Intelligence."""

from __future__ import annotations

import json

import pandas as pd

from src.config import PROCESSED_DIR, PROVENANCE_SIMULATED


def test_inventory_snapshot_formulas():
    inv = pd.read_csv(PROCESSED_DIR / "inventory_snapshot.csv")
    assert len(inv) > 0
    assert (inv["safety_stock"] >= 0).all()
    assert (inv["reorder_point"] >= inv["safety_stock"]).all()
    assert (inv["inventory_turnover_ratio"] > 0).all()
    assert (inv["stockout_risk_score"].between(0, 100)).all()
    assert (inv["stock_balance_origin"] == PROVENANCE_SIMULATED).all()
    assert set(inv["stock_status"].unique()).issubset(
        {"Critical Stockout Risk", "Low Stock", "Optimal", "Excess Inventory"}
    )


def test_shipment_corridors_and_modes():
    corridors = pd.read_csv(PROCESSED_DIR / "shipment_corridors.csv")
    modes = pd.read_csv(PROCESSED_DIR / "shipment_mode_summary.csv")
    summary = json.loads((PROCESSED_DIR / "phase4_summary.json").read_text(encoding="utf-8"))

    assert len(corridors) > 0
    assert len(modes) >= 3
    assert summary["shipment_intelligence"]["on_time_shipments"] + summary["shipment_intelligence"]["late_shipments"] == summary["shipment_intelligence"]["total_shipments"]
