"""Phase 4 runner: Inventory & Shipment Intelligence."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

import pandas as pd

from src.analytics.inventory_intelligence import compute_inventory_intelligence
from src.analytics.shipment_intelligence import compute_shipment_intelligence
from src.config import PROCESSED_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("nexus.phase4")


def run_phase4_analytics() -> Dict[str, Any]:
    orders_path = PROCESSED_DIR / "orders_clean.csv"
    if not orders_path.exists():
        raise FileNotFoundError(f"Missing {orders_path}. Run Phase 2 first.")

    df = pd.read_csv(orders_path)

    inv_df, inv_summary = compute_inventory_intelligence(df)
    inv_df.to_csv(PROCESSED_DIR / "inventory_snapshot.csv", index=False)

    corridors_df, modes_df, ship_summary = compute_shipment_intelligence(df)
    corridors_df.to_csv(PROCESSED_DIR / "shipment_corridors.csv", index=False)
    modes_df.to_csv(PROCESSED_DIR / "shipment_mode_summary.csv", index=False)

    summary = {
        "inventory_intelligence": inv_summary,
        "shipment_intelligence": ship_summary,
    }
    (PROCESSED_DIR / "phase4_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info(
        "Phase 4 complete: %d SKUs | %d critical stockout | %d corridors",
        inv_summary["total_skus"],
        inv_summary["critical_stockout_risk_count"],
        ship_summary["total_corridors"],
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(run_phase4_analytics(), indent=2))
