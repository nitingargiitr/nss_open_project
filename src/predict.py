"""Generate multi-day resource demand forecasts with uncertainty bands."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.data_pipeline import build_dataset, fill_data_gaps
from src.features import add_calendar_features, add_lag_features, add_rolling_features
from src.utils import PROJECT_ROOT, load_config


def _prepare_latest_features(df: pd.DataFrame, feature_cols: list[str]) -> pd.DataFrame:
    df = df.copy()
    df = add_calendar_features(df)
    df = add_lag_features(
        df,
        target_cols=[
            "rainfall_mm",
            "river_discharge_m3s",
            "flood_incidents",
            "affected_population",
        ],
    )
    df = add_rolling_features(
        df,
        cols=["rainfall_mm", "river_discharge_m3s", "flood_incidents", "affected_population"],
    )
    latest = df.groupby("district").tail(1).copy()
    return latest[feature_cols]


def _load_horizon_metrics(horizon: int) -> dict:
    metrics_path = PROJECT_ROOT / load_config()["paths"]["metrics"]
    with open(metrics_path, encoding="utf-8") as f:
        all_metrics = json.load(f)
    key = f"h{horizon}"
    if key not in all_metrics:
        raise KeyError(f"No metrics for horizon {horizon}. Run training first.")
    return all_metrics[key]


def forecast_resources(
    district: str | None = None,
    horizon: int = 7,
    config: dict | None = None,
) -> pd.DataFrame:
    cfg = config or load_config()
    model_dir = PROJECT_ROOT / cfg["paths"]["model_dir"]
    resources = cfg["resources"]
    norms = cfg["sphere_norms"]

    model_path = model_dir / f"lgbm_affected_population_h{horizon}.joblib"
    feature_path = model_dir / f"features_affected_population_h{horizon}.json"

    if not model_path.exists():
        raise FileNotFoundError(
            f"Model not found: {model_path}. Run `python -m src.train` first."
        )

    df = fill_data_gaps(build_dataset(cfg))
    if district:
        df = df[df["district"] == district]

    model = joblib.load(model_path)
    with open(feature_path, encoding="utf-8") as f:
        feature_cols = json.load(f)

    X = _prepare_latest_features(df, feature_cols)
    districts = df.groupby("district").tail(1)["district"].values
    pred_affected = np.maximum(0, np.expm1(model.predict(X)))

    horizon_metrics = _load_horizon_metrics(horizon)
    rows: list[dict] = []

    for resource in resources:
        res_mape = horizon_metrics["resources"][resource]["mape"] / 100
        uplift = 1.05 if resource == "medical_kits" else 1.0

        for i, dist in enumerate(districts):
            person_days = float(pred_affected[i])
            point = person_days * norms[resource] * uplift
            low = point * (1 - res_mape)
            high = point * (1 + res_mape)
            rows.append(
                {
                    "district": dist,
                    "resource": resource,
                    "horizon_days": horizon,
                    "affected_population": round(person_days),
                    "forecast": round(point),
                    "lower_bound": round(max(0, low)),
                    "upper_bound": round(high),
                    "uncertainty_pct": round(res_mape * 100, 1),
                    "forecast_date": pd.Timestamp.now().normalize(),
                    "valid_until": pd.Timestamp.now().normalize()
                    + pd.Timedelta(days=horizon),
                }
            )

    return pd.DataFrame(rows)


def decision_recommendation(
    forecast_row: pd.Series,
    surge_threshold_pct: float = 50.0,
) -> dict:
    """Translate probabilistic forecast into yes/no pre-positioning guidance."""
    point = forecast_row["forecast"]
    upper = forecast_row["upper_bound"]
    uncertainty = forecast_row["uncertainty_pct"]

    if uncertainty > 25:
        action = "MONITOR"
        rationale = (
            "High model uncertainty — maintain buffer stock, "
            "re-check daily with IMD rainfall alerts."
        )
    elif upper > point * (1 + surge_threshold_pct / 100):
        action = "PRE-POSITION"
        rationale = (
            "Upper bound indicates significant surge risk — "
            "move supplies to district hub within 48 hours."
        )
    elif point > 0:
        action = "STANDBY"
        rationale = (
            "Moderate demand expected — keep regional warehouse "
            "stock ready; no emergency dispatch yet."
        )
    else:
        action = "NO ACTION"
        rationale = "Low predicted demand — routine stock levels sufficient."

    return {
        "action": action,
        "rationale": rationale,
        "confidence": "LOW" if uncertainty > 25 else "MEDIUM" if uncertainty > 15 else "HIGH",
    }
