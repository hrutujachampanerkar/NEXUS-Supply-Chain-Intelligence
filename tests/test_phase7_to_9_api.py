"""Automated tests for Phase 7 (AWS S3 local mirror) & Phase 9 (FastAPI backend)."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient

from aws.s3_adapter import NexusStorageAdapter
from backend.app.main import app

client = TestClient(app)


def test_aws_local_mirror_adapter(tmp_path: Path):
    adapter = NexusStorageAdapter()
    assert adapter.mode in ("LOCAL_MIRROR", "AWS_S3")
    sample = tmp_path / "test_artifact.txt"
    sample.write_text("nexus-test", encoding="utf-8")
    uri = adapter.upload_file(sample, "analytics-outputs")
    assert "test_artifact.txt" in uri
    objs = adapter.list_objects("analytics-outputs")
    assert "test_artifact.txt" in objs


def test_all_core_api_endpoints():
    for path in [
        "/api/health",
        "/api/overview",
        "/api/corridors",
        "/api/suppliers",
        "/api/procurement",
        "/api/inventory",
        "/api/shipments",
        "/api/forecast",
        "/api/models",
        "/api/pipelines",
    ]:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"

    ov = client.get("/api/overview").json()
    assert ov["kpis"]["total_procurement_spend"] > 0
    assert ov["kpis"]["total_suppliers"] == 30

    sup_detail = client.get("/api/suppliers/SUP-001")
    assert sup_detail.status_code == 200
    assert "monthly_trends" in sup_detail.json()


def test_live_delay_prediction_and_upload_and_export():
    pred = client.post(
        "/api/predict-delay",
        json={
            "shipping_mode": "First Class",
            "market": "LATAM",
            "country_iso3": "BRA",
            "days_shipment_scheduled": 1,
            "order_item_quantity": 4,
            "procurement_spend": 950.0,
            "order_month": 11,
            "lpi_overall": 3.2,
        },
    )
    assert pred.status_code == 200
    body = pred.json()
    assert 0.0 <= body["predicted_delay_probability"] <= 1.0
    assert body["risk_tier"] in ("High Risk", "Medium Risk", "Low Risk")
    assert body["provenance"] == "PREDICTED_VALUE"

    csv_bytes = b"sku,qty,price\nA-1,10,25.5\nA-2,5,40.0\n"
    up = client.post("/api/upload-csv", files={"file": ("demo.csv", io.BytesIO(csv_bytes), "text/csv")})
    assert up.status_code == 200
    assert up.json()["row_count"] == 2
    assert up.json()["completeness_pct"] == 100.0

    exp = client.get("/api/export/suppliers")
    assert exp.status_code == 200
    assert "supplier_node_id" in exp.text
