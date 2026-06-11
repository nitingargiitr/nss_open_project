"""Feature engineering for tabular time-series forecasting."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils import load_config


# Hazard signals used for lag / rolling history.
HAZARD_COLS = [
    "rainfall_mm",
    "river_discharge_m3s",
    "flood_incidents",
    "affected_population",
]
# Slower-moving drivers used for seasonal-state features.
SEASONAL_COLS = ["rainfall_mm", "river_discharge_m3s", "affected_population"]


def add_calendar_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["day_of_year"] = df["date"].dt.dayofyear
    df["month"] = df["date"].dt.month
    df["week_of_year"] = df["date"].dt.isocalendar().week.astype(int)
    df["is_monsoon"] = df["month"].isin([6, 7, 8, 9]).astype(int)
    df["sin_doy"] = np.sin(2 * np.pi * df["day_of_year"] / 365.25)
    df["cos_doy"] = np.cos(2 * np.pi * df["day_of_year"] / 365.25)
    return df


def add_lag_features(
    df: pd.DataFrame,
    target_cols: list[str],
    lags: list[int] | None = None,
    group_col: str = "district",
) -> pd.DataFrame:
    cfg = load_config()
    lags = lags or cfg["model"]["lag_features"]
    df = df.sort_values([group_col, "date"]).copy()

    for col in target_cols:
        for lag in lags:
            df[f"{col}_lag_{lag}"] = df.groupby(group_col)[col].shift(lag)

    return df


def add_rolling_features(
    df: pd.DataFrame,
    cols: list[str],
    windows: list[int] | None = None,
    group_col: str = "district",
) -> pd.DataFrame:
    cfg = load_config()
    windows = windows or cfg["model"]["rolling_windows"]
    df = df.sort_values([group_col, "date"]).copy()

    for col in cols:
        for w in windows:
            df[f"{col}_roll_mean_{w}"] = (
                df.groupby(group_col)[col]
                .transform(lambda s, window=w: s.rolling(window, min_periods=1).mean())
            )
            df[f"{col}_roll_std_{w}"] = (
                df.groupby(group_col)[col]
                .transform(lambda s, window=w: s.rolling(window, min_periods=1).std())
                .fillna(0)
            )

    return df


def add_seasonal_state_features(
    df: pd.DataFrame,
    cols: list[str] | None = None,
    group_col: str = "district",
) -> pd.DataFrame:
    """
    Longer-memory hazard state: 60/90-day rolling sums and a 14-day EWM.
    These capture the slow build-up of monsoon/flood conditions that drives
    multi-week cumulative demand.
    """
    cols = cols or SEASONAL_COLS
    df = df.sort_values([group_col, "date"]).copy()
    for col in cols:
        for w in (60, 90):
            df[f"{col}_rollsum_{w}"] = df.groupby(group_col)[col].transform(
                lambda s, window=w: s.rolling(window, min_periods=1).sum()
            )
        df[f"{col}_ewm"] = df.groupby(group_col)[col].transform(
            lambda s: s.ewm(span=14, min_periods=1).mean()
        )
    return df


def add_district_code(df: pd.DataFrame) -> pd.DataFrame:
    """Stable integer id per district (config order) for use as a categorical."""
    cfg = load_config()
    codes = {d["name"]: i for i, d in enumerate(cfg["districts"])}
    df = df.copy()
    df["district_id"] = df["district"].map(codes).astype(int)
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Full feature pipeline shared by training and inference."""
    df = add_calendar_features(df)
    df = add_lag_features(df, target_cols=HAZARD_COLS)
    df = add_rolling_features(df, cols=HAZARD_COLS)
    df = add_seasonal_state_features(df)
    df = add_district_code(df)
    return df


def add_horizon_target(
    df: pd.DataFrame,
    col: str,
    horizon: int,
    group_col: str = "district",
) -> pd.Series:
    """Cumulative demand over the next `horizon` days from each date."""
    parts = []
    for _, grp in df.groupby(group_col):
        s = grp[col].values
        n = len(s)
        out = np.full(n, np.nan)
        for i in range(n - horizon):
            out[i] = s[i + 1 : i + 1 + horizon].sum()
        parts.append(pd.Series(out, index=grp.index))
    return pd.concat(parts).sort_index()


def build_feature_matrix(
    df: pd.DataFrame,
    target: str = "affected_population",
    horizon: int = 7,
) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """
    Features at time t predict cumulative target over the next `horizon` days.
    """
    df = engineer_features(df.copy())

    df[f"target_{target}"] = add_horizon_target(df, target, horizon)
    df = df.dropna(subset=[f"target_{target}"])

    exclude = {
        "date",
        "district",
        f"target_{target}",
        *load_config()["resources"],
    }
    feature_cols = [c for c in df.columns if c not in exclude]
    X = df[feature_cols].copy()
    y = df[f"target_{target}"]
    meta = df[["date", "district"]].copy()
    return X, y, meta
