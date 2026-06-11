"""
Train LightGBM model on affected population, derive resource demand via SPHERE norms.

Metrics: MAE, RMSE, MAPE per resource on chronological hold-out set.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

from src.data_pipeline import build_dataset, fill_data_gaps
from src.features import add_horizon_target, build_feature_matrix
from src.utils import PROJECT_ROOT, ensure_dirs, load_config


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    mask = y_true > 0
    if mask.sum() == 0:
        return 0.0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def chronological_split(
    meta: pd.DataFrame, test_days: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Three-way chronological split: train | validation | test.

    The validation window (same length as test, immediately before it) drives
    early stopping and model selection, keeping the test set untouched.
    """
    last = meta["date"].max()
    test_cutoff = last - pd.Timedelta(days=test_days)
    val_cutoff = test_cutoff - pd.Timedelta(days=test_days)
    train_idx = (meta["date"] <= val_cutoff).values
    val_idx = ((meta["date"] > val_cutoff) & (meta["date"] <= test_cutoff)).values
    test_idx = (meta["date"] > test_cutoff).values
    return train_idx, val_idx, test_idx


def derive_resources(
    affected_pop: np.ndarray,
    norms: dict[str, float],
    horizon: int,
) -> dict[str, np.ndarray]:
    """Convert cumulative affected-person-days to resource totals via SPHERE norms."""
    person_days = affected_pop  # cumulative affected population over horizon
    return {
        res: person_days * norms[res]
        for res in norms
    }


def train_all_models(horizon: int = 7, config: dict | None = None) -> dict:
    cfg = config or load_config()
    model_dir = PROJECT_ROOT / cfg["paths"]["model_dir"]
    ensure_dirs(model_dir)

    df = fill_data_gaps(build_dataset(cfg))
    resources = cfg["resources"]
    norms = cfg["sphere_norms"]
    test_days = cfg["model"]["test_size_days"]
    random_state = cfg["model"]["random_state"]

    X, y, meta = build_feature_matrix(df, target="affected_population", horizon=horizon)
    train_idx, val_idx, test_idx = chronological_split(meta, test_days)

    X_train, X_val, X_test = X.iloc[train_idx], X.iloc[val_idx], X.iloc[test_idx]
    y_train = np.log1p(y.iloc[train_idx])
    y_val = y.iloc[val_idx].values
    y_test = y.iloc[test_idx].values

    # Tuned via randomized search on the validation window (real data).
    # Shallow + regularized trees generalize best for multi-week horizons.
    model = lgb.LGBMRegressor(
        n_estimators=2000,
        learning_rate=0.01,
        max_depth=6,
        num_leaves=31,
        subsample=0.9,
        colsample_bytree=0.7,
        min_child_samples=50,
        reg_lambda=5.0,
        random_state=random_state,
        verbose=-1,
    )
    model.fit(
        X_train,
        y_train,
        eval_set=[(X_val, np.log1p(y_val))],
        categorical_feature=["district_id"],
        callbacks=[lgb.early_stopping(80, verbose=False)],
    )

    pred_affected = np.maximum(0, np.expm1(model.predict(X_test)))

    model_path = model_dir / f"lgbm_affected_population_h{horizon}.joblib"
    feature_path = model_dir / f"features_affected_population_h{horizon}.json"
    joblib.dump(model, model_path)
    with open(feature_path, "w", encoding="utf-8") as f:
        json.dump(list(X.columns), f)

    importance = pd.DataFrame(
        {"feature": X.columns, "importance": model.feature_importances_}
    ).sort_values("importance", ascending=False)
    importance["resource"] = "affected_population"

    all_metrics: dict = {
        "horizon_days": horizon,
        "affected_population": {
            "mae": float(mean_absolute_error(y_test, pred_affected)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, pred_affected))),
            "mape": mape(y_test, pred_affected),
            "n_train": int(train_idx.sum()),
            "n_test": int(test_idx.sum()),
            "model_path": str(model_path.relative_to(PROJECT_ROOT)),
        },
        "resources": {},
    }

    test_meta = meta.iloc[test_idx].copy()
    for resource in resources:
        actual = add_horizon_target(df, resource, horizon)
        y_res_actual = actual.loc[test_meta.index].values

        derived = derive_resources(pred_affected, norms, horizon)[resource]

        all_metrics["resources"][resource] = {
            "mae": float(mean_absolute_error(y_res_actual, derived)),
            "rmse": float(np.sqrt(mean_squared_error(y_res_actual, derived))),
            "mape": mape(y_res_actual, derived),
            "n_train": int(train_idx.sum()),
            "n_test": int(test_idx.sum()),
        }

    mape_values = [m["mape"] for m in all_metrics["resources"].values()]
    all_metrics["average_mape"] = float(np.mean(mape_values))
    all_metrics["meets_target"] = bool(
        all_metrics["average_mape"] < cfg["model"]["target_mape_threshold"]
    )

    return all_metrics, importance


def train_all_horizons(config: dict | None = None) -> dict:
    cfg = config or load_config()
    results: dict = {}
    all_importance: list[pd.DataFrame] = []

    for horizon in cfg["data"]["forecast_horizons"]:
        metrics, importance = train_all_models(horizon=horizon, config=cfg)
        results[f"h{horizon}"] = metrics
        all_importance.append(importance)

    metrics_path = PROJECT_ROOT / cfg["paths"]["metrics"]
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    imp_path = PROJECT_ROOT / cfg["paths"]["feature_importance"]
    pd.concat(all_importance, ignore_index=True).to_csv(imp_path, index=False)

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Train forecasting models")
    parser.add_argument("--horizon", type=int, default=None, help="Single horizon; omit for all")
    args = parser.parse_args()

    if args.horizon:
        metrics, importance = train_all_models(horizon=args.horizon)
        metrics_path = PROJECT_ROOT / load_config()["paths"]["metrics"]
        existing = {}
        if metrics_path.exists():
            with open(metrics_path, encoding="utf-8") as f:
                existing = json.load(f)
        existing[f"h{args.horizon}"] = metrics
        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2)
        imp_path = PROJECT_ROOT / load_config()["paths"]["feature_importance"]
        importance.to_csv(imp_path, index=False)
        print(json.dumps(metrics, indent=2))
    else:
        all_metrics = train_all_horizons()
        print(json.dumps(all_metrics, indent=2))


if __name__ == "__main__":
    main()
