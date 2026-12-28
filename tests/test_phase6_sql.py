"""Automated tests for Phase 6 SQLite Star Schema, Views & 26 Analytical Queries."""

from __future__ import annotations

import re
import sqlite3

from src.config import BASE_DIR, PROCESSED_DIR


def test_warehouse_tables_and_views():
    db_path = PROCESSED_DIR / "nexus_local.db"
    assert db_path.exists(), "nexus_local.db missing"
    with sqlite3.connect(db_path) as conn:
        for table in [
            "dim_category",
            "dim_product",
            "dim_supplier",
            "dim_location",
            "dim_warehouse",
            "dim_date",
            "fact_procurement",
            "fact_shipments",
            "fact_inventory",
            "fact_demand_forecast",
        ]:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert cnt > 0, f"Table {table} is empty"

        kpi_row = conn.execute("SELECT * FROM vw_executive_kpis").fetchone()
        assert kpi_row is not None and kpi_row[1] > 0


def test_all_26_sql_queries_execute():
    sql_text = (BASE_DIR / "sql" / "queries" / "25_advanced_analytics.sql").read_text(encoding="utf-8")
    # Split on semicolon; keep executable SELECT/WITH statements
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    queries = []
    for stmt in statements:
        non_comment = "\n".join(line for line in stmt.splitlines() if not line.strip().startswith("--")).strip()
        if non_comment and re.match(r"^(SELECT|WITH)\b", non_comment, re.IGNORECASE):
            queries.append(non_comment)

    assert len(queries) >= 25, f"Expected >=25 queries, found {len(queries)}"
    with sqlite3.connect(PROCESSED_DIR / "nexus_local.db") as conn:
        for idx, q in enumerate(queries, start=1):
            rows = conn.execute(q).fetchall()
            assert len(rows) >= 1, f"Query Q{idx:02d} returned no rows"
