"""Centralized configuration, paths, provenance labels, and reference mappings for NEXUS."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLE_DIR = DATA_DIR / "sample"
EDA_FIGURES_DIR = PROCESSED_DIR / "eda_figures"
MODELS_DIR = BASE_DIR / "models"
DOCS_DIR = BASE_DIR / "docs"

for _d in (RAW_DIR, PROCESSED_DIR, SAMPLE_DIR, EDA_FIGURES_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Strict data provenance tags
PROVENANCE_REAL = "REAL_SOURCE"
PROVENANCE_DERIVED = "DERIVED_ANALYTICAL"
PROVENANCE_SIMULATED = "SIMULATED_SCENARIO"
PROVENANCE_PREDICTED = "PREDICTED_VALUE"

# NEXUS enterprise calm color palette (light mode)
NEXUS_PALETTE = {
    "bg": "#F4F6F2",
    "card": "#FFFFFF",
    "primary": "#6F9488",
    "secondary": "#819DB4",
    "muted_sage": "#DCE7DF",
    "text": "#35464A",
    "text_muted": "#75827E",
    "border": "#E1E8E2",
    "success": "#6F9D83",
    "warning": "#D0A46E",
    "critical": "#BD7E80",
    "info": "#829CB5",
}

# World Bank LPI Indicator codes
LPI_INDICATORS = {
    "LP.LPI.OVRL.XQ": "lpi_overall",
    "LP.LPI.CUST.XQ": "lpi_customs",
    "LP.LPI.INFR.XQ": "lpi_infrastructure",
    "LP.LPI.ITSH.XQ": "lpi_international_shipments",
    "LP.LPI.LOGC.XQ": "lpi_logistics_competence",
    "LP.LPI.TRAC.XQ": "lpi_tracking_tracing",
    "LP.LPI.TIME.XQ": "lpi_timeliness",
}

# Standardized country name -> ISO-3 mapping for common DataCo & global supply chain countries
COUNTRY_TO_ISO3 = {
    "Estados Unidos": "USA",
    "United States": "USA",
    "USA": "USA",
    "México": "MEX",
    "Mexico": "MEX",
    "Francia": "FRA",
    "France": "FRA",
    "Alemania": "DEU",
    "Germany": "DEU",
    "Australia": "AUS",
    "Brasil": "BRA",
    "Brazil": "BRA",
    "Reino Unido": "GBR",
    "United Kingdom": "GBR",
    "China": "CHN",
    "Italia": "ITA",
    "Italy": "ITA",
    "España": "ESP",
    "Spain": "ESP",
    "India": "IND",
    "Indonesia": "IDN",
    "Honduras": "HND",
    "El Salvador": "SLV",
    "Guatemala": "GTM",
    "Nicaragua": "NIC",
    "República Dominicana": "DOM",
    "Dominican Republic": "DOM",
    "Cuba": "CUB",
    "Colombia": "COL",
    "Argentina": "ARG",
    "Venezuela": "VEN",
    "Perú": "PER",
    "Peru": "PER",
    "Chile": "CHL",
    "Ecuador": "ECU",
    "Puerto Rico": "PRI",
    "Canadá": "CAN",
    "Canada": "CAN",
    "Japón": "JPN",
    "Japan": "JPN",
    "Corea del Sur": "KOR",
    "South Korea": "KOR",
    "Singapore": "SGP",
    "Singapur": "SGP",
    "Vietnam": "VNM",
    "Tailandia": "THA",
    "Thailand": "THA",
    "Malasia": "MYS",
    "Malaysia": "MYS",
    "Filipinas": "PHL",
    "Philippines": "PHL",
    "Países Bajos": "NLD",
    "Netherlands": "NLD",
    "Bélgica": "BEL",
    "Belgium": "BEL",
    "Polonia": "POL",
    "Poland": "POL",
    "Turquía": "TUR",
    "Turkey": "TUR",
    "Suecia": "SWE",
    "Sweden": "SWE",
    "Noruega": "NOR",
    "Norway": "NOR",
    "Dinamarca": "DNK",
    "Denmark": "DNK",
    "Suiza": "CHE",
    "Switzerland": "CHE",
    "Rusia": "RUS",
    "Russia": "RUS",
    "Sudáfrica": "ZAF",
    "South Africa": "ZAF",
    "Egipto": "EGY",
    "Egypt": "EGY",
    "Nigeria": "NGA",
    "Kenia": "KEN",
    "Kenya": "KEN",
    "Arabia Saudita": "SAU",
    "Saudi Arabia": "SAU",
    "Emiratos Árabes Unidos": "ARE",
    "United Arab Emirates": "ARE",
    "UAE": "ARE",
    "Nueva Zelanda": "NZL",
    "New Zealand": "NZL",
    "Irlanda": "IRL",
    "Ireland": "IRL",
    "Portugal": "PRT",
    "Austria": "AUT",
    "Ucrania": "UKR",
    "Ukraine": "UKR",
    "Pakistán": "PAK",
    "Pakistan": "PAK",
    "Bangladés": "BGD",
    "Bangladesh": "BGD",
    "Marruecos": "MAR",
    "Morocco": "MAR",
    "Argelia": "DZA",
    "Algeria": "DZA",
    "Panamá": "PAN",
    "Panama": "PAN",
    "Costa Rica": "CRI",
}

# Columns that directly leak shipment delay target (must NEVER be used as ML features)
DELAY_TARGET_LEAKAGE_COLS = {
    "delivery_status",
    "days_shipping_real",
    "late_delivery_risk",
    "is_late_delivery",
    "delivery_delay_days",
    "delay_bucket",
    "order_status",
    "shipping_date",
}
