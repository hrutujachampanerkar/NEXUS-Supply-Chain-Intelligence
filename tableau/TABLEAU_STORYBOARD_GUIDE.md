# NEXUS Tableau Data Storytelling Guide

**Purpose:** Focused on interactive geographic & corridor storytelling (distinct from Power BI's executive KPI scorecard layout).

### Recommended Data Extracts (`data/processed/`)
- `shipment_corridors.csv` (World Bank LPI macro indicators + actual corridor delay rates)
- `supplier_scorecard.csv` (hub coordinates, tier, spend share)
- `procurement_monthly_trends.csv` (longitudinal story points)
- `demand_forecast.csv` (forecast story slide)

### Story Points (4 Interactive Slides)
1. **Global Exposure Map:** Filled/symbol map sizing bubbles by `total_spend` and coloring by `late_pct`, with LPI sub-dimensions in tooltip.
2. **SLA Breach Deep-Dive:** Side-by-side slope/dumbbell chart comparing `avg_scheduled_days` vs. `avg_actual_days` across shipping modes and markets.
3. **Concentration & Dependency:** Treemap of Regional Market → Category → Supplier Node showing spend concentration.
4. **Forward Demand Horizon:** Dual-band line chart contrasting actual demand, validation error, and 6-month forecast interval.
