# NEXUS Power BI Multi-Page Report Build Guide

Connect **Power BI Desktop** to the generated star-schema files in `data/processed/` (`nexus_local.db` via SQLite ODBC or direct CSV imports: `orders_clean.csv`, `supplier_scorecard.csv`, `inventory_snapshot.csv`, `shipment_corridors.csv`, `demand_forecast.csv`, `shipment_delay_predictions.csv`). Paste all measures from `powerbi/DAX_MEASURES.dax`.

### Report Pages (5 Pages)
1. **Executive Control Tower:** KPI cards (Suppliers, Total Spend, Shipments, On-Time %, Avg Delay, Inventory Value, Watchlist Suppliers), global supplier bubble map, monthly spend & late-rate trend, delay bucket donut.
2. **Supplier Intelligence:** Ranked supplier matrix, Performance Score bar chart, risk tier donut, spend vs. on-time scatter plot, supplier drill-through tooltip.
3. **Procurement Analytics:** Spend by category bar, MoM spend growth waterfall, Pareto supplier spend share curve, price CV% variance scatter, recommendation card summary.
4. **Inventory Intelligence:** Stock status distribution, Critical Stockout table, Turnover vs. Days of Supply quadrant, excess inventory value by category.
5. **Predictive Risk:** Predicted delay probability histogram, high-risk shipments by mode, historical + 6-month forecast fan chart with CI bands, model comparison matrix.
