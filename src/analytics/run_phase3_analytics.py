"""Phase 3 runner: Supplier & Procurement Intelligence."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

import pandas as pd

from src.analytics.procurement_intelligence import compute_procurement_analytics
from src.analytics.supplier_intelligence import compute_supplier_scorecard
from src.config import PROCESSED_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("nexus.phase3")


def run_phase3_analytics() -> Dict[str, Any]:
    orders_path = PROCESSED_DIR / "orders_clean.csv"
    if not orders_path.exists():
        raise FileNotFoundError(f"Missing {orders_path}. Run Phase 2 pipeline first.")

    df = pd.read_csv(orders_path)

    # 1. Supplier Intelligence
    scorecard, sup_monthly, sup_summary = compute_supplier_scorecard(df)
    scorecard.to_csv(PROCESSED_DIR / "supplier_scorecard.csv", index=False)
    sup_monthly.to_csv(PROCESSED_DIR / "supplier_monthly_trends.csv", index=False)

    # 2. Procurement Intelligence
    cat_df, proc_monthly, recs, proc_summary = compute_procurement_analytics(df, scorecard)
    cat_df.to_csv(PROCESSED_DIR / "procurement_category_summary.csv", index=False)
    proc_monthly.to_csv(PROCESSED_DIR / "procurement_monthly_trends.csv", index=False)
    (PROCESSED_DIR / "procurement_recommendations.json").write_text(json.dumps(recs, indent=2), encoding="utf-8")

    summary = {
        "supplier_intelligence": sup_summary,
        "procurement_intelligence": proc_summary,
    }
    (PROCESSED_DIR / "phase3_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info(
        "Phase 3 complete: %d suppliers scored | total spend=$%s | est savings=$%s",
        sup_summary["total_supplier_nodes"],
        f"{proc_summary['total_procurement_spend']:,.2f}",
        f"{proc_summary['total_estimated_savings_usd']:,.2f}",
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(run_phase3_analytics(), indent=2))
