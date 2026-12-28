"""Shipment Delay Prediction Pipeline for NEXUS.

Compares Logistic Regression, Random Forest, Gradient Boosting, and XGBoost
on a strictly leak-free feature set using a chronological 80/20 train/test split.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier, XGBRFClassifier

from src.config import DELAY_TARGET_LEAKAGE_COLS, MODELS_DIR, PROCESSED_DIR, PROVENANCE_PREDICTED

SAFE_CATEGORICAL_FEATURES = [
    "shipping_mode",
    "category_name",
    "market",
    "order_region",
    "country_iso3",
    "customer_segment",
]

SAFE_NUMERIC_FEATURES = [
    "days_shipment_scheduled",
    "order_item_quantity",
    "procurement_spend",
    "order_item_discount_rate",
    "order_month",
    "order_quarter",
    "order_day_of_week",
    "is_weekend_order",
    "lpi_overall",
    "lpi_customs",
    "lpi_infrastructure",
    "lpi_timeliness",
]


def _get_safe_features(df: pd.DataFrame) -> Tuple[List[str], List[str]]:
    cat_cols = [c for c in SAFE_CATEGORICAL_FEATURES if c in df.columns]
    num_cols = [c for c in SAFE_NUMERIC_FEATURES if c in df.columns]
    for c in cat_cols + num_cols:
        assert c not in DELAY_TARGET_LEAKAGE_COLS, f"Data leakage detected: {c}"
    return cat_cols, num_cols


def _build_preprocessor(cat_cols: List[str], num_cols: List[str]) -> ColumnTransformer:
    cat_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    num_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    return ColumnTransformer(
        [
            ("cat", cat_pipe, cat_cols),
            ("num", num_pipe, num_cols),
        ]
    )


def _extract_feature_importance(pipe: Pipeline, cat_cols: List[str], num_cols: List[str]) -> List[Dict[str, Any]]:
    pre = pipe.named_steps["preprocessor"]
    clf = pipe.named_steps["model"]
    feature_names: List[str] = []
    if cat_cols:
        ohe = pre.named_transformers_["cat"].named_steps["ohe"]
        feature_names.extend(ohe.get_feature_names_out(cat_cols).tolist())
    feature_names.extend(num_cols)

    if hasattr(clf, "feature_importances_"):
        importances = clf.feature_importances_
    elif hasattr(clf, "coef_"):
        importances = np.abs(clf.coef_[0])
    else:
        return []

    total = float(np.sum(importances)) or 1.0
    pairs = [
        {"feature": name, "importance": round(float(val / total), 4)}
        for name, val in zip(feature_names, importances)
    ]
    pairs.sort(key=lambda x: x["importance"], reverse=True)
    return pairs[:12]


def train_and_evaluate_delay_models(df: pd.DataFrame) -> Dict[str, Any]:
    """Train 4 classifiers chronologically, persist best model & batch predictions."""
    work = df.sort_values("order_date").reset_index(drop=True).copy()
    cat_cols, num_cols = _get_safe_features(work)
    feature_cols = cat_cols + num_cols
    target_col = "is_late_delivery"

    split_idx = int(len(work) * 0.80)
    train_df = work.iloc[:split_idx]
    test_df = work.iloc[split_idx:]

    X_train, y_train = train_df[feature_cols], train_df[target_col].astype(int)
    X_test, y_test = test_df[feature_cols], test_df[target_col].astype(int)

    candidates = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Decision Tree": DecisionTreeClassifier(max_depth=7, min_samples_leaf=20, random_state=42),
        "Random Forest (XGB-RF)": XGBRFClassifier(
            n_estimators=180,
            max_depth=8,
            subsample=0.8,
            colsample_bynode=0.8,
            eval_metric="logloss",
            random_state=42,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=140,
            learning_rate=0.06,
            max_depth=4,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="logloss",
            random_state=42,
        ),
    }

    results: List[Dict[str, Any]] = []
    trained_pipes: Dict[str, Pipeline] = {}

    for name, estimator in candidates.items():
        pipe = Pipeline(
            [
                ("preprocessor", _build_preprocessor(cat_cols, num_cols)),
                ("model", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        y_proba = pipe.predict_proba(X_test)[:, 1]
        cm = confusion_matrix(y_test, y_pred).tolist()

        metrics = {
            "model_name": name,
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
            "confusion_matrix": cm,
        }
        results.append(metrics)
        trained_pipes[name] = pipe

    results.sort(key=lambda r: r["roc_auc"], reverse=True)
    best_name = results[0]["model_name"]
    best_pipe = trained_pipes[best_name]
    importances = _extract_feature_importance(best_pipe, cat_cols, num_cols)

    # Persist best model artifact & metadata
    model_path = MODELS_DIR / "delay_prediction_model.joblib"
    joblib.dump(
        {
            "pipeline": best_pipe,
            "model_name": best_name,
            "categorical_features": cat_cols,
            "numeric_features": num_cols,
            "feature_columns": feature_cols,
        },
        model_path,
    )

    # Score entire dataset for operational monitoring (clearly tagged PREDICTED_VALUE)
    all_proba = best_pipe.predict_proba(work[feature_cols])[:, 1]
    preds_df = pd.DataFrame(
        {
            "order_id": work["order_id"],
            "order_date": work["order_date"],
            "order_country": work["order_country"],
            "country_iso3": work["country_iso3"],
            "market": work["market"] if "market" in work.columns else "",
            "shipping_mode": work["shipping_mode"],
            "category_name": work["category_name"],
            "supplier_node_id": work["supplier_node_id"],
            "supplier_node_name": work["supplier_node_name"],
            "procurement_spend": work["procurement_spend"],
            "actual_is_late": work[target_col].astype(int),
            "predicted_delay_probability": np.round(all_proba, 4),
            "predicted_risk_tier": pd.Series(all_proba).apply(
                lambda p: "High Risk" if p >= 0.70 else "Medium Risk" if p >= 0.45 else "Low Risk"
            ).values,
            "provenance": PROVENANCE_PREDICTED,
        }
    )
    preds_df.to_csv(PROCESSED_DIR / "shipment_delay_predictions.csv", index=False)

    payload = {
        "task": "Shipment Delay Prediction (Binary Classification)",
        "split_strategy": "Chronological 80/20 split by order_date (no random leakage)",
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "train_date_range": [str(train_df["order_date"].min()), str(train_df["order_date"].max())],
        "test_date_range": [str(test_df["order_date"].min()), str(test_df["order_date"].max())],
        "excluded_leakage_columns": sorted(list(DELAY_TARGET_LEAKAGE_COLS)),
        "features_used": feature_cols,
        "best_model": best_name,
        "best_roc_auc": results[0]["roc_auc"],
        "best_accuracy": results[0]["accuracy"],
        "best_f1": results[0]["f1_score"],
        "model_comparison": results,
        "top_features": importances,
        "model_artifact_path": str(model_path),
        "limitations": (
            "Model uses pre-dispatch features only. True carrier telemetry, port congestion, "
            "and weather feeds are not present in public datasets."
        ),
    }
    (MODELS_DIR / "delay_model_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
