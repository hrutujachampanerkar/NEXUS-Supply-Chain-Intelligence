"""World Bank Logistics Performance Index (LPI) ingestion module.

Fetches real country-level macro logistics indicators from the public World Bank API v2
(CC BY 4.0, no API key required). Caches results locally in data/raw/ and falls back
gracefully to the cached file or a minimal bundled reference snapshot when offline.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import pandas as pd
import requests

from src.config import LPI_INDICATORS, PROVENANCE_REAL, RAW_DIR

logger = logging.getLogger(__name__)

WB_API_BASE = "https://api.worldbank.org/v2/country/all/indicator"

# Compact offline reference snapshot from World Bank LPI 2023 published rankings
# Used ONLY when both live API and local raw cache are unreachable.
OFFLINE_LPI_2023_FALLBACK = [
    ("SGP", "Singapore", 2023, 4.3, 4.2, 4.6, 4.0, 4.4, 4.4, 4.3),
    ("FIN", "Finland", 2023, 4.2, 4.0, 4.2, 4.1, 4.2, 4.2, 4.3),
    ("DNK", "Denmark", 2023, 4.1, 4.1, 4.1, 3.6, 4.1, 4.3, 4.1),
    ("DEU", "Germany", 2023, 4.1, 3.9, 4.3, 3.7, 4.2, 4.2, 4.1),
    ("NLD", "Netherlands", 2023, 4.1, 3.9, 4.2, 3.7, 4.2, 4.2, 4.0),
    ("CHE", "Switzerland", 2023, 4.1, 4.1, 4.4, 3.6, 4.3, 4.2, 4.2),
    ("AUT", "Austria", 2023, 4.0, 3.7, 3.9, 3.8, 4.0, 4.2, 4.3),
    ("BEL", "Belgium", 2023, 4.0, 3.9, 4.1, 3.8, 4.2, 4.0, 4.2),
    ("CAN", "Canada", 2023, 4.0, 4.0, 4.3, 3.6, 4.2, 4.1, 4.1),
    ("JPN", "Japan", 2023, 3.9, 3.9, 4.2, 3.3, 4.1, 4.0, 4.0),
    ("SWE", "Sweden", 2023, 4.0, 4.0, 4.2, 3.4, 4.2, 4.1, 4.2),
    ("ARE", "United Arab Emirates", 2023, 4.0, 3.7, 4.1, 3.8, 4.0, 4.1, 4.2),
    ("FRA", "France", 2023, 3.9, 3.7, 3.8, 3.7, 3.8, 4.0, 4.1),
    ("ESP", "Spain", 2023, 3.9, 3.6, 3.8, 3.7, 3.9, 4.1, 4.2),
    ("USA", "United States", 2023, 3.8, 3.7, 3.9, 3.4, 3.9, 4.2, 3.8),
    ("GBR", "United Kingdom", 2023, 3.7, 3.5, 3.7, 3.5, 3.7, 4.0, 3.7),
    ("ITA", "Italy", 2023, 3.7, 3.4, 3.8, 3.4, 3.8, 3.9, 3.9),
    ("AUS", "Australia", 2023, 3.7, 3.7, 4.1, 3.1, 3.9, 4.1, 3.6),
    ("CHN", "China", 2023, 3.7, 3.3, 4.0, 3.6, 3.8, 3.8, 3.7),
    ("KOR", "South Korea", 2023, 3.8, 3.9, 4.1, 3.4, 3.8, 3.8, 3.8),
    ("NZL", "New Zealand", 2023, 3.6, 3.4, 3.8, 3.2, 3.9, 3.8, 3.6),
    ("POL", "Poland", 2023, 3.6, 3.4, 3.5, 3.3, 3.6, 3.8, 3.9),
    ("IRL", "Ireland", 2023, 3.6, 3.4, 3.5, 3.5, 3.6, 3.7, 3.7),
    ("MYS", "Malaysia", 2023, 3.6, 3.3, 3.6, 3.7, 3.7, 3.7, 3.7),
    ("THA", "Thailand", 2023, 3.5, 3.3, 3.7, 3.5, 3.5, 3.6, 3.5),
    ("IND", "India", 2023, 3.4, 3.0, 3.2, 3.5, 3.5, 3.4, 3.6),
    ("TUR", "Turkey", 2023, 3.4, 3.0, 3.4, 3.4, 3.5, 3.5, 3.6),
    ("ZAF", "South Africa", 2023, 3.7, 3.3, 3.6, 3.6, 3.8, 3.6, 3.8),
    ("PRT", "Portugal", 2023, 3.4, 3.2, 3.6, 3.1, 3.5, 3.7, 3.6),
    ("VNM", "Vietnam", 2023, 3.3, 3.1, 3.2, 3.3, 3.2, 3.4, 3.3),
    ("BRA", "Brazil", 2023, 3.2, 2.9, 3.2, 2.9, 3.3, 3.2, 3.5),
    ("SAU", "Saudi Arabia", 2023, 3.4, 3.0, 3.6, 3.3, 3.3, 3.5, 3.6),
    ("PHL", "Philippines", 2023, 3.3, 2.8, 3.2, 3.1, 3.3, 3.3, 3.9),
    ("CHL", "Chile", 2023, 3.0, 3.0, 2.8, 2.7, 3.1, 3.0, 3.2),
    ("IDN", "Indonesia", 2023, 3.0, 2.8, 2.9, 3.0, 2.9, 3.0, 3.3),
    ("COL", "Colombia", 2023, 2.9, 2.5, 2.9, 3.0, 3.1, 2.9, 3.2),
    ("PER", "Peru", 2023, 3.0, 2.6, 2.5, 3.0, 2.7, 3.0, 3.3),
    ("MEX", "Mexico", 2023, 2.9, 2.5, 2.8, 2.8, 3.0, 3.1, 3.5),
    ("ARG", "Argentina", 2023, 2.8, 2.7, 2.8, 2.7, 2.7, 2.9, 3.1),
    ("EGY", "Egypt", 2023, 3.1, 2.8, 3.0, 3.2, 2.9, 2.9, 3.6),
    ("PAN", "Panama", 2023, 3.0, 2.8, 3.3, 2.8, 3.0, 2.9, 3.2),
    ("CRI", "Costa Rica", 2023, 2.9, 2.4, 2.5, 2.8, 2.9, 3.0, 3.5),
    ("DOM", "Dominican Republic", 2023, 2.8, 2.6, 2.7, 2.6, 2.8, 2.8, 3.2),
    ("ECU", "Ecuador", 2023, 2.9, 2.6, 2.5, 2.9, 2.8, 3.0, 3.4),
    ("GTM", "Guatemala", 2023, 2.6, 2.4, 2.4, 2.5, 2.5, 2.5, 3.1),
    ("HND", "Honduras", 2023, 2.8, 2.6, 2.5, 2.8, 2.7, 2.8, 3.2),
    ("SLV", "El Salvador", 2023, 2.5, 2.2, 2.2, 2.6, 2.4, 2.5, 3.0),
    ("NGA", "Nigeria", 2023, 2.6, 2.4, 2.4, 2.5, 2.3, 2.7, 3.1),
    ("KEN", "Kenya", 2023, 2.8, 2.6, 2.5, 2.8, 2.6, 2.9, 3.1),
    ("PAK", "Pakistan", 2023, 2.5, 2.3, 2.4, 2.6, 2.5, 2.6, 2.7),
    ("BGD", "Bangladesh", 2023, 2.6, 2.3, 2.3, 2.6, 2.7, 2.4, 3.0),
    ("MAR", "Morocco", 2023, 2.6, 2.3, 2.4, 2.6, 2.5, 2.6, 3.0),
    ("DZA", "Algeria", 2023, 2.5, 2.3, 2.1, 2.6, 2.4, 2.5, 2.8),
    ("UKR", "Ukraine", 2023, 2.7, 2.4, 2.4, 2.8, 2.6, 2.6, 3.1),
    ("RUS", "Russia", 2023, 2.6, 2.4, 2.7, 2.3, 2.6, 2.5, 2.9),
    ("VEN", "Venezuela", 2023, 2.3, 2.0, 2.0, 2.2, 2.2, 2.2, 2.5),
]


def _build_offline_fallback() -> pd.DataFrame:
    cols = [
        "country_iso3",
        "country_name",
        "lpi_year",
        "lpi_overall",
        "lpi_customs",
        "lpi_infrastructure",
        "lpi_international_shipments",
        "lpi_logistics_competence",
        "lpi_tracking_tracing",
        "lpi_timeliness",
    ]
    df = pd.DataFrame(OFFLINE_LPI_2023_FALLBACK, columns=cols)
    df["data_origin"] = PROVENANCE_REAL
    df["source_note"] = "worldbank_lpi_2023_bundled_snapshot"
    df["is_macro_indicator"] = True
    return df


def fetch_worldbank_lpi(
    cache_path: Optional[Path] = None,
    force_refresh: bool = False,
    timeout_seconds: int = 12,
) -> pd.DataFrame:
    """Fetch World Bank LPI scores, preferring fresh API -> local cache -> bundled snapshot."""
    target = cache_path or (RAW_DIR / "worldbank_lpi.csv")

    if target.exists() and not force_refresh:
        logger.info("Loading cached World Bank LPI data from %s", target)
        return pd.read_csv(target)

    frames = []
    try:
        for code, col_name in LPI_INDICATORS.items():
            url = f"{WB_API_BASE}/{code}?format=json&per_page=10000&mrnev=1"
            resp = requests.get(url, timeout=timeout_seconds)
            resp.raise_for_status()
            payload = resp.json()
            if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
                continue
            rows = []
            for item in payload[1]:
                iso3 = item.get("countryiso3code")
                val = item.get("value")
                year = item.get("date")
                country = (item.get("country") or {}).get("value")
                if iso3 and val is not None and year:
                    rows.append(
                        {
                            "country_iso3": iso3,
                            "country_name": country,
                            "lpi_year": int(year),
                            col_name: float(val),
                        }
                    )
            if rows:
                frames.append(pd.DataFrame(rows))

        if not frames:
            raise ValueError("No LPI indicator records returned by World Bank API.")

        merged = frames[0]
        for f in frames[1:]:
            merged = merged.merge(
                f.drop(columns=["country_name"], errors="ignore"),
                on=["country_iso3", "lpi_year"],
                how="outer",
            )

        # Keep latest edition per country
        merged = (
            merged.sort_values(["country_iso3", "lpi_year"])
            .groupby("country_iso3", as_index=False)
            .last()
        )
        merged["data_origin"] = PROVENANCE_REAL
        merged["source_note"] = "worldbank_api_v2_live"
        merged["is_macro_indicator"] = True

        target.parent.mkdir(parents=True, exist_ok=True)
        merged.to_csv(target, index=False)
        logger.info("Saved live World Bank LPI (%d countries) to %s", len(merged), target)
        return merged
    except Exception as exc:
        logger.warning("World Bank API fetch failed (%s). Using fallback snapshot.", exc)
        if target.exists():
            return pd.read_csv(target)
        df = _build_offline_fallback()
        target.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(target, index=False)
        return df
