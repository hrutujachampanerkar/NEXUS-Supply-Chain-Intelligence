"""DataCo Smart Supply Chain loader & configurable CSV ingestion module.

Auto-detects real DataCoSupplyChainDataset.csv in data/raw/.
If absent, generates a clearly labelled SIMULATED_SCENARIO test dataset in data/sample/
matching DataCo's column schema so ETL, analytics, ML, SQL, and API pipelines can be
verified end-to-end without fabricating real company transactions.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

from src.config import PROVENANCE_REAL, PROVENANCE_SIMULATED, RAW_DIR, SAMPLE_DIR

logger = logging.getLogger(__name__)

# Canonical column rename mapping from DataCo raw headers -> snake_case warehouse names
DATACO_COLUMN_MAP: Dict[str, str] = {
    "Type": "payment_type",
    "Days for shipping (real)": "days_shipping_real",
    "Days for shipment (scheduled)": "days_shipment_scheduled",
    "Benefit per order": "benefit_per_order",
    "Sales per customer": "sales_per_customer",
    "Delivery Status": "delivery_status",
    "Late_delivery_risk": "late_delivery_risk",
    "Category Id": "category_id",
    "Category Name": "category_name",
    "Customer City": "customer_city",
    "Customer Country": "customer_country",
    "Customer Id": "customer_id",
    "Customer Segment": "customer_segment",
    "Customer State": "customer_state",
    "Department Id": "department_id",
    "Department Name": "department_name",
    "Latitude": "latitude",
    "Longitude": "longitude",
    "Market": "market",
    "Order City": "order_city",
    "Order Country": "order_country",
    "order date (DateOrders)": "order_date",
    "Order Id": "order_id",
    "Order Item Cardprod Id": "product_card_id",
    "Order Item Discount": "order_item_discount",
    "Order Item Discount Rate": "order_item_discount_rate",
    "Order Item Id": "order_item_id",
    "Order Item Product Price": "order_item_product_price",
    "Order Item Profit Ratio": "order_item_profit_ratio",
    "Order Item Quantity": "order_item_quantity",
    "Sales": "sales",
    "Order Item Total": "order_item_total",
    "Order Profit Per Order": "order_profit_per_order",
    "Order Region": "order_region",
    "Order State": "order_state",
    "Order Status": "order_status",
    "Product Card Id": "product_card_id",
    "Product Category Id": "category_id",
    "Product Name": "product_name",
    "Product Price": "product_price",
    "shipping date (DateOrders)": "shipping_date",
    "Shipping Mode": "shipping_mode",
}

REQUIRED_CORE_COLUMNS = [
    "order_id",
    "order_date",
    "shipping_mode",
    "category_name",
    "product_name",
    "order_item_quantity",
    "order_item_total",
    "days_shipping_real",
    "days_shipment_scheduled",
    "order_country",
]


def _normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    renamed = {}
    for col in df.columns:
        clean = str(col).strip()
        if clean in DATACO_COLUMN_MAP:
            renamed[col] = DATACO_COLUMN_MAP[clean]
        else:
            renamed[col] = (
                clean.lower()
                .replace(" ", "_")
                .replace("(", "")
                .replace(")", "")
                .replace("-", "_")
            )
    out = df.rename(columns=renamed)
    # Deduplicate columns if DataCo contains both Product Category Id and Category Id
    out = out.loc[:, ~out.columns.duplicated(keep="first")]
    return out


def generate_simulated_dataco_sample(
    output_path: Optional[Path] = None,
    n_rows: int = 3600,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a clearly labelled SIMULATED_SCENARIO sample matching DataCo schema.

    Covers 24 months (2024-01 to 2025-12) so chronological demand forecasting,
    delay classification, supplier scoring, and inventory risk pipelines can be
    rigorously tested locally before dropping in the full Kaggle CSV.
    """
    rng = np.random.default_rng(seed)

    departments = [
        (1, "Fitness", ["Cardio Equipment", "Strength Training", "Yoga & Recovery"]),
        (2, "Apparel", ["Cleats", "Women's Apparel", "Men's Footwear"]),
        (3, "Golf", ["Golf Apparel", "Shop By Sport", "Accessories"]),
        (4, "Fan Shop", ["Indoor/Outdoor Games", "Camping & Hiking", "Water Sports"]),
        (5, "Outdoors", ["Fishing", "Hunting & Shooting", "Bikes & Cycling"]),
        (6, "Electronics", ["Smart Sensors", "Audio & Comms", "Power Systems"]),
    ]

    markets = {
        "LATAM": [
            ("Brazil", "Sao Paulo", -23.55, -46.63, "South America"),
            ("Mexico", "Mexico City", 19.43, -99.13, "Central America"),
            ("Colombia", "Bogota", 4.71, -74.07, "South America"),
            ("Chile", "Santiago", -33.45, -70.66, "South America"),
        ],
        "Europe": [
            ("Germany", "Hamburg", 53.55, 9.99, "Western Europe"),
            ("France", "Paris", 48.86, 2.35, "Western Europe"),
            ("United Kingdom", "London", 51.51, -0.13, "Northern Europe"),
            ("Italy", "Milan", 45.46, 9.19, "Southern Europe"),
            ("Spain", "Madrid", 40.42, -3.70, "Southern Europe"),
            ("Netherlands", "Rotterdam", 51.92, 4.48, "Western Europe"),
        ],
        "Pacific Asia": [
            ("China", "Shanghai", 31.23, 121.47, "Eastern Asia"),
            ("India", "Mumbai", 19.08, 72.88, "South Asia"),
            ("Singapore", "Singapore", 1.35, 103.82, "Southeast Asia"),
            ("Japan", "Tokyo", 35.68, 139.65, "Eastern Asia"),
            ("Australia", "Sydney", -33.87, 151.21, "Oceania"),
            ("Vietnam", "Ho Chi Minh City", 10.82, 106.63, "Southeast Asia"),
        ],
        "USCA": [
            ("United States", "Los Angeles", 34.05, -118.24, "US Center"),
            ("United States", "Chicago", 41.88, -87.63, "US Center"),
            ("Canada", "Toronto", 43.65, -79.38, "Canada"),
        ],
        "Africa": [
            ("South Africa", "Johannesburg", -26.20, 28.04, "Southern Africa"),
            ("Nigeria", "Lagos", 6.52, 3.38, "West Africa"),
            ("Egypt", "Cairo", 30.04, 31.24, "North Africa"),
        ],
    }

    shipping_modes = [
        ("Standard Class", 4, 0.34),
        ("Second Class", 2, 0.62),
        ("First Class", 1, 0.80),
        ("Same Day", 0, 0.45),
    ]

    market_names = list(markets.keys())
    market_weights = [0.22, 0.28, 0.26, 0.16, 0.08]
    mode_names = [m[0] for m in shipping_modes]
    mode_weights = [0.55, 0.22, 0.16, 0.07]

    # Risk multiplier per region so models learn real-like structured signal
    country_delay_bias = {
        "Nigeria": 1.3,
        "Venezuela": 1.4,
        "Brazil": 0.9,
        "India": 0.6,
        "Vietnam": 0.5,
        "Mexico": 0.7,
        "Colombia": 0.8,
        "Egypt": 0.7,
        "Germany": -0.7,
        "Singapore": -0.9,
        "Netherlands": -0.8,
        "Japan": -0.7,
        "Switzerland": -0.8,
    }

    start = pd.Timestamp("2024-01-01")
    end = pd.Timestamp("2025-12-31")
    total_days = (end - start).days

    # Generate dates with slight Q4 seasonality
    raw_days = rng.integers(0, total_days + 1, size=n_rows)
    order_dates = pd.to_datetime([start + pd.Timedelta(days=int(d)) for d in raw_days])

    rows = []
    cat_id_map = {}
    next_cat_id = 1
    prod_id_map = {}
    next_prod_id = 1001

    for i in range(n_rows):
        dept_id, dept_name, cats = departments[int(rng.integers(0, len(departments)))]
        cat_name = cats[int(rng.integers(0, len(cats)))]
        if cat_name not in cat_id_map:
            cat_id_map[cat_name] = next_cat_id
            next_cat_id += 1
        cat_id = cat_id_map[cat_name]

        variant = int(rng.integers(1, 5))
        prod_name = f"{cat_name} Pro-Series {variant}"
        if prod_name not in prod_id_map:
            prod_id_map[prod_name] = next_prod_id
            next_prod_id += 1
        prod_id = prod_id_map[prod_name]

        market = rng.choice(market_names, p=market_weights)
        c_list = markets[market]
        country, city, lat, lon, region = c_list[int(rng.integers(0, len(c_list)))]

        mode_idx = int(rng.choice(len(shipping_modes), p=mode_weights))
        mode_name, scheduled_days, base_late_prob = shipping_modes[mode_idx]

        order_date = order_dates[i]
        month_factor = 0.08 if order_date.month in (11, 12) else 0.0
        bias = country_delay_bias.get(country, 0.0)
        qty = int(rng.integers(1, 8))
        unit_price = round(float(rng.uniform(28.0, 420.0) * (1.2 if dept_name == "Electronics" else 1.0)), 2)
        discount_rate = round(float(rng.choice([0.0, 0.05, 0.1, 0.15, 0.2], p=[0.4, 0.2, 0.2, 0.15, 0.05])), 2)
        sales = round(unit_price * qty, 2)
        discount = round(sales * discount_rate, 2)
        total = round(sales - discount, 2)
        profit_ratio = round(float(rng.normal(0.14, 0.12)), 4)
        benefit = round(total * profit_ratio, 2)

        late_prob = float(np.clip(base_late_prob + month_factor + bias * 0.18 + (qty > 4) * 0.06, 0.05, 0.94))
        is_late = int(rng.random() < late_prob)
        if is_late:
            extra_days = int(rng.choice([1, 2, 3, 4, 5], p=[0.38, 0.28, 0.18, 0.10, 0.06]))
            real_days = scheduled_days + extra_days
            status = "Late delivery"
        else:
            early = int(rng.choice([0, 1], p=[0.6, 0.4]))
            real_days = max(0, scheduled_days - early)
            status = "Shipping on time" if early == 0 else "Advance shipping"

        shipping_date = order_date + pd.Timedelta(days=real_days)

        rows.append(
            {
                "Type": rng.choice(["DEBIT", "TRANSFER", "PAYMENT", "CASH"], p=[0.4, 0.28, 0.22, 0.1]),
                "Days for shipping (real)": real_days,
                "Days for shipment (scheduled)": scheduled_days,
                "Benefit per order": benefit,
                "Sales per customer": total,
                "Delivery Status": status,
                "Late_delivery_risk": is_late,
                "Category Id": cat_id,
                "Category Name": cat_name,
                "Customer City": city,
                "Customer Country": country,
                "Customer Id": int(rng.integers(10000, 12500)),
                "Customer Segment": rng.choice(["Consumer", "Corporate", "Home Office"], p=[0.52, 0.30, 0.18]),
                "Customer State": city,
                "Department Id": dept_id,
                "Department Name": dept_name,
                "Latitude": round(lat + float(rng.normal(0, 0.4)), 4),
                "Longitude": round(lon + float(rng.normal(0, 0.4)), 4),
                "Market": market,
                "Order City": city,
                "Order Country": country,
                "order date (DateOrders)": order_date.strftime("%Y-%m-%d %H:%M:%S"),
                "Order Id": 50000 + i,
                "Order Item Discount": discount,
                "Order Item Discount Rate": discount_rate,
                "Order Item Id": 100000 + i,
                "Order Item Product Price": unit_price,
                "Order Item Profit Ratio": profit_ratio,
                "Order Item Quantity": qty,
                "Sales": sales,
                "Order Item Total": total,
                "Order Profit Per Order": benefit,
                "Order Region": region,
                "Order State": city,
                "Order Status": "COMPLETE" if rng.random() < 0.85 else "CLOSED",
                "Product Card Id": prod_id,
                "Product Name": prod_name,
                "Product Price": unit_price,
                "shipping date (DateOrders)": shipping_date.strftime("%Y-%m-%d %H:%M:%S"),
                "Shipping Mode": mode_name,
                "data_origin": PROVENANCE_SIMULATED,
            }
        )

    df = pd.DataFrame(rows)
    target = output_path or (SAMPLE_DIR / "simulated_dataco_sample.csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target, index=False)
    logger.warning(
        "Generated SIMULATED_SCENARIO sample (%d rows) at %s. Drop real DataCoSupplyChainDataset.csv in data/raw/ to run on real Kaggle data.",
        len(df),
        target,
    )
    return df


def load_supply_chain_sample(raw_path: Optional[Path] = None) -> Tuple[Optional[pd.DataFrame], str]:
    """Load optional isolated Kaggle supply_chain_data.csv (100 rows, CC0) if present."""
    candidate = raw_path or (RAW_DIR / "supply_chain_data.csv")
    if candidate.exists():
        df = pd.read_csv(candidate, encoding="latin-1")
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
        df["data_origin"] = PROVENANCE_REAL
        df["source_dataset"] = "kaggle_supply_chain_analysis_cc0"
        return df, str(candidate)
    return None, "not_provided"


def load_orders_dataset(custom_csv_path: Optional[Path] = None) -> Tuple[pd.DataFrame, str, str]:
    """Load orders dataset from custom path -> data/raw/DataCoSupplyChainDataset.csv -> simulated sample.

    Returns (dataframe, data_origin_tag, source_path_description).
    """
    candidates = []
    if custom_csv_path is not None:
        candidates.append((Path(custom_csv_path), PROVENANCE_REAL))
    candidates.extend(
        [
            (RAW_DIR / "DataCoSupplyChainDataset.csv", PROVENANCE_REAL),
            (RAW_DIR / "dataco_supply_chain.csv", PROVENANCE_REAL),
        ]
    )

    for path, origin in candidates:
        if path.exists():
            logger.info("Loading real dataset from %s", path)
            try:
                df = pd.read_csv(path, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(path, encoding="latin-1")
            df = _normalize_headers(df)
            df["data_origin"] = origin
            return df, origin, str(path)

    sample_path = SAMPLE_DIR / "simulated_dataco_sample.csv"
    if sample_path.exists():
        logger.info("Loading existing SIMULATED_SCENARIO sample from %s", sample_path)
        df = pd.read_csv(sample_path)
    else:
        df = generate_simulated_dataco_sample(sample_path)
    df = _normalize_headers(df)
    df["data_origin"] = PROVENANCE_SIMULATED
    return df, PROVENANCE_SIMULATED, str(sample_path)
