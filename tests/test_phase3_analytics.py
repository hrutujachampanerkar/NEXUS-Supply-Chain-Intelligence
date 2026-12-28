"""Automated tests for Phase 3 Supplier & Procurement Intelligence."""

from __future__ import annotations

import json

import pandas as pd

from src.config import PROCESSED_DIR


def test_supplier_scorecard_validity():
    sc = pd.read_csv(PROCESSED_DIR / "supplier_scorecard.csv")
    assert len(sc) > 0
    assert (sc["performance_score"].between(0, 100)).all()
    assert set(sc["risk_tier"].unique()).issubset(
        {"High performing", "Reliable", "Needs monitoring", "High risk"}
    )
    # Spend shares should sum close to 100%
    assert 99.5 <= sc["spend_share_pct"].sum() <= 100.5
    assert (sc["rank"] == range(1, len(sc) + 1)).all()


def test_procurement_outputs_and_recommendations():
    cat = pd.read_csv(PROCESSED_DIR / "procurement_category_summary.csv")
    monthly = pd.read_csv(PROCESSED_DIR / "procurement_monthly_trends.csv")
    recs = json.loads((PROCESSED_DIR / "procurement_recommendations.json").read_text(encoding="utf-8"))
    summary = json.loads((PROCESSED_DIR / "phase3_summary.json").read_text(encoding="utf-8"))

    assert 99.5 <= cat["spend_share_pct"].sum() <= 100.5
    assert len(monthly) >= 12
    assert len(recs) >= 2
    assert all(r["estimated_savings_usd"] >= 0 for r in recs)
    assert 0 <= summary["supplier_intelligence"]["spend_hhi"] <= 10000
    assert summary["procurement_intelligence"]["total_procurement_spend"] > 0
