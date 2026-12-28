"""NEXUS Supply Chain & Procurement Intelligence Platform — FastAPI Backend.

Every metric is served dynamically from the local SQLite star-schema warehouse
(data/processed/nexus_local.db), processed analytics JSON/CSVs, and the trained
ML artifact (models/delay_prediction_model.joblib). Zero hardcoded KPIs.
"""

from __future__ import annotations

import io
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from aws.s3_adapter import NexusStorageAdapter
from src.config import BASE_DIR, MODELS_DIR, PROCESSED_DIR, PROVENANCE_PREDICTED

DB_PATH = PROCESSED_DIR / "nexus_local.db"
MODEL_PATH = MODELS_DIR / "delay_prediction_model.joblib"

app = FastAPI(
    title="NEXUS Supply Chain & Procurement Intelligence API",
    description="Enterprise analytics, predictive risk, forecasting, and data quality API.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

EXPORTABLE_DATASETS: Dict[str, Path] = {
    "orders": PROCESSED_DIR / "orders_clean.csv",
    "suppliers": PROCESSED_DIR / "supplier_scorecard.csv",
    "procurement_categories": PROCESSED_DIR / "procurement_category_summary.csv",
    "procurement_monthly": PROCESSED_DIR / "procurement_monthly_trends.csv",
    "inventory": PROCESSED_DIR / "inventory_snapshot.csv",
    "corridors": PROCESSED_DIR / "shipment_corridors.csv",
    "shipment_predictions": PROCESSED_DIR / "shipment_delay_predictions.csv",
    "demand_forecast": PROCESSED_DIR / "demand_forecast.csv",
    "stockout_risk": PROCESSED_DIR / "stockout_risk_predictions.csv",
}


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default if default is not None else {}
    return json.loads(path.read_text(encoding="utf-8"))


def _query_db(sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
    if not DB_PATH.exists():
        raise HTTPException(status_code=503, detail="Local warehouse DB not initialized.")
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def _load_delay_model() -> Dict[str, Any]:
    if not MODEL_PATH.exists():
        raise HTTPException(status_code=503, detail="Trained delay prediction model not found.")
    return joblib.load(MODEL_PATH)


class DelayPredictionRequest(BaseModel):
    shipping_mode: str = Field(default="First Class")
    category_name: str = Field(default="Cleats")
    market: str = Field(default="LATAM")
    order_region: str = Field(default="South America")
    country_iso3: str = Field(default="BRA")
    customer_segment: str = Field(default="Consumer")
    days_shipment_scheduled: float = Field(default=1.0, ge=0, le=30)
    order_item_quantity: int = Field(default=3, ge=1, le=1000)
    procurement_spend: float = Field(default=750.0, gt=0)
    order_item_discount_rate: float = Field(default=0.05, ge=0, le=0.9)
    order_month: int = Field(default=11, ge=1, le=12)
    order_quarter: int = Field(default=4, ge=1, le=4)
    order_day_of_week: int = Field(default=2, ge=0, le=6)
    is_weekend_order: int = Field(default=0, ge=0, le=1)
    lpi_overall: float = Field(default=3.2, ge=1.0, le=5.0)
    lpi_customs: float = Field(default=2.9, ge=1.0, le=5.0)
    lpi_infrastructure: float = Field(default=3.2, ge=1.0, le=5.0)
    lpi_timeliness: float = Field(default=3.5, ge=1.0, le=5.0)


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    storage = NexusStorageAdapter()
    return {
        "status": "ok",
        "service": "NEXUS Control Tower API",
        "database_ready": DB_PATH.exists(),
        "ml_model_ready": MODEL_PATH.exists(),
        "storage_mode": storage.mode,
    }


@app.get("/api/overview")
def get_executive_overview() -> Dict[str, Any]:
    kpis = _query_db("SELECT * FROM vw_executive_kpis")[0]
    monthly = _query_db("SELECT * FROM vw_monthly_trend")
    delay_buckets = _query_db(
        "SELECT delay_bucket, COUNT(*) AS count FROM fact_shipments GROUP BY delay_bucket ORDER BY count DESC"
    )
    regional = _query_db(
        """
        SELECT market, COUNT(*) AS orders,
               ROUND(SUM(procurement_spend), 2) AS spend,
               ROUND(AVG(is_late_delivery) * 100.0, 2) AS late_pct
        FROM fact_shipments
        GROUP BY market
        ORDER BY spend DESC
        """
    )
    p3 = _read_json(PROCESSED_DIR / "phase3_summary.json", {})
    p4 = _read_json(PROCESSED_DIR / "phase4_summary.json", {})
    p5 = _read_json(PROCESSED_DIR / "phase5_ml_summary.json", {})
    eda = _read_json(PROCESSED_DIR / "eda_summary.json", {})
    recs = _read_json(PROCESSED_DIR / "procurement_recommendations.json", [])

    return {
        "kpis": {
            **kpis,
            "total_inventory_value": p4.get("inventory_intelligence", {}).get("total_inventory_value", 0),
            "estimated_savings_usd": p3.get("procurement_intelligence", {}).get("total_estimated_savings_usd", 0),
            "spend_hhi": p3.get("supplier_intelligence", {}).get("spend_hhi", 0),
            "best_delay_auc": p5.get("delay_prediction", {}).get("best_roc_auc", 0),
        },
        "data_origin": eda.get("data_origin", "UNKNOWN"),
        "monthly_trend": monthly,
        "delay_buckets": delay_buckets,
        "regional_breakdown": regional,
        "recommendations": recs,
    }


@app.get("/api/corridors")
def get_corridors() -> Dict[str, Any]:
    corridors = pd.read_csv(PROCESSED_DIR / "shipment_corridors.csv").fillna("").to_dict(orient="records")
    modes = pd.read_csv(PROCESSED_DIR / "shipment_mode_summary.csv").fillna("").to_dict(orient="records")
    return {
        "corridors": corridors,
        "shipping_modes": modes,
        "disclaimer": "World Bank LPI scores are national macro benchmarks (REAL_SOURCE), not real-time shipment disruption alerts.",
    }


@app.get("/api/suppliers")
def get_suppliers(
    tier: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    sql = "SELECT * FROM supplier_performance WHERE 1=1"
    params: List[Any] = []
    if tier and tier != "All":
        sql += " AND risk_tier = ?"
        params.append(tier)
    if search:
        sql += " AND (LOWER(supplier_node_name) LIKE ? OR LOWER(supplier_node_id) LIKE ?)"
        q = f"%{search.lower()}%"
        params.extend([q, q])
    sql += " ORDER BY rank ASC"
    rows = _query_db(sql, tuple(params))
    p3 = _read_json(PROCESSED_DIR / "phase3_summary.json", {})
    return {
        "suppliers": rows,
        "summary": p3.get("supplier_intelligence", {}),
    }


@app.get("/api/suppliers/{supplier_id}")
def get_supplier_detail(supplier_id: str) -> Dict[str, Any]:
    rows = _query_db("SELECT * FROM supplier_performance WHERE supplier_node_id = ?", (supplier_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Supplier node not found.")
    trends_df = pd.read_csv(PROCESSED_DIR / "supplier_monthly_trends.csv")
    trends = trends_df[trends_df["supplier_node_id"] == supplier_id].to_dict(orient="records")
    return {"supplier": rows[0], "monthly_trends": trends}


@app.get("/api/procurement")
def get_procurement() -> Dict[str, Any]:
    categories = pd.read_csv(PROCESSED_DIR / "procurement_category_summary.csv").fillna(0).to_dict(orient="records")
    monthly = pd.read_csv(PROCESSED_DIR / "procurement_monthly_trends.csv").fillna(0).to_dict(orient="records")
    recs = _read_json(PROCESSED_DIR / "procurement_recommendations.json", [])
    summary = _read_json(PROCESSED_DIR / "phase3_summary.json", {}).get("procurement_intelligence", {})
    return {
        "summary": summary,
        "categories": categories,
        "monthly_trends": monthly,
        "recommendations": recs,
    }


@app.get("/api/inventory")
def get_inventory(status: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    sql = "SELECT * FROM stockout_risk_predictions WHERE 1=1"
    params: List[Any] = []
    if status and status != "All":
        sql += " AND stock_status = ?"
        params.append(status)
    sql += " ORDER BY stockout_risk_score DESC"
    items = _query_db(sql, tuple(params))
    p4 = _read_json(PROCESSED_DIR / "phase4_summary.json", {}).get("inventory_intelligence", {})
    p5 = _read_json(PROCESSED_DIR / "phase5_ml_summary.json", {}).get("stockout_risk", {})
    return {
        "items": items,
        "summary": p4,
        "stockout_summary": p5,
    }


@app.get("/api/shipments")
def get_shipments(
    risk_tier: Optional[str] = Query(default=None),
    shipping_mode: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> Dict[str, Any]:
    sql = "SELECT * FROM shipment_delay_predictions WHERE 1=1"
    params: List[Any] = []
    if risk_tier and risk_tier != "All":
        sql += " AND predicted_risk_tier = ?"
        params.append(risk_tier)
    if shipping_mode and shipping_mode != "All":
        sql += " AND shipping_mode = ?"
        params.append(shipping_mode)
    sql += " ORDER BY predicted_delay_probability DESC LIMIT ?"
    params.append(limit)
    rows = _query_db(sql, tuple(params))
    modes = pd.read_csv(PROCESSED_DIR / "shipment_mode_summary.csv").to_dict(orient="records")
    p4 = _read_json(PROCESSED_DIR / "phase4_summary.json", {}).get("shipment_intelligence", {})
    return {"shipments": rows, "modes": modes, "summary": p4}


@app.post("/api/predict-delay")
def predict_shipment_delay(req: DelayPredictionRequest) -> Dict[str, Any]:
    bundle = _load_delay_model()
    pipe = bundle["pipeline"]
    feature_cols = bundle["feature_columns"]
    row_dict = req.model_dump()
    X = pd.DataFrame([[row_dict.get(c) for c in feature_cols]], columns=feature_cols)
    prob = float(pipe.predict_proba(X)[0, 1])
    risk_tier = "High Risk" if prob >= 0.70 else "Medium Risk" if prob >= 0.45 else "Low Risk"
    recommendation = (
        "Add buffer lead time, upgrade carrier SLA, or shift lane before dispatch."
        if risk_tier == "High Risk"
        else "Monitor transit milestones closely and confirm carrier handoff."
        if risk_tier == "Medium Risk"
        else "Proceed with standard shipping schedule."
    )
    return {
        "model_used": bundle["model_name"],
        "predicted_delay_probability": round(prob, 4),
        "delay_probability_pct": round(prob * 100.0, 2),
        "risk_tier": risk_tier,
        "recommended_action": recommendation,
        "provenance": PROVENANCE_PREDICTED,
    }


@app.get("/api/forecast")
def get_demand_forecast() -> Dict[str, Any]:
    df = pd.read_csv(PROCESSED_DIR / "demand_forecast.csv")
    records = df.where(pd.notna(df), None).to_dict(orient="records")
    metrics = _read_json(MODELS_DIR / "demand_forecast_metrics.json", {})
    return {"series": records, "metrics": metrics}


@app.get("/api/models")
def get_model_performance() -> Dict[str, Any]:
    return {
        "delay_prediction": _read_json(MODELS_DIR / "delay_model_metrics.json", {}),
        "demand_forecasting": _read_json(MODELS_DIR / "demand_forecast_metrics.json", {}),
        "stockout_risk": _read_json(PROCESSED_DIR / "phase5_ml_summary.json", {}).get("stockout_risk", {}),
    }


@app.get("/api/pipelines")
def get_pipeline_status() -> Dict[str, Any]:
    history = _read_json(PROCESSED_DIR / "pipeline_history.json", [])
    latest_run = _read_json(PROCESSED_DIR / "pipeline_run_log.json", {})
    dq = _read_json(PROCESSED_DIR / "data_quality_report.json", {})
    storage = NexusStorageAdapter()
    return {
        "latest_run": latest_run,
        "history": history,
        "data_quality": dq,
        "storage_mode": storage.mode,
    }


@app.post("/api/upload-csv")
async def upload_csv_preview(file: UploadFile = File(...)) -> Dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}")

    missing_summary = {col: int(cnt) for col, cnt in df.isna().sum().items() if int(cnt) > 0}
    preview = df.head(10).where(pd.notna(df.head(10)), None).to_dict(orient="records")
    return {
        "filename": file.filename,
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "columns": [str(c) for c in df.columns],
        "missing_values": missing_summary,
        "completeness_pct": round(float((1.0 - df.isna().sum().sum() / max(df.size, 1)) * 100), 2),
        "preview_rows": preview,
    }


@app.get("/api/export/{dataset}")
def export_dataset(dataset: str) -> FileResponse:
    path = EXPORTABLE_DATASETS.get(dataset)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail=f"Dataset '{dataset}' not found.")
    return FileResponse(path, media_type="text/csv", filename=path.name)
