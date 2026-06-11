"""
Generate realistic synthetic district-level daily data for coastal Odisha.

The generator encodes documented patterns:
- Monsoon rainfall peaks (Jun–Sep)
- Cyclone/Fani (May 2019) and Amphan (May 2020) shock events
- River gauge correlation with flood incidents
- SPHERE-norm-derived resource demand from affected population

Replace with real IMD/NDMA/Bhuvan feeds by swapping load_raw_data().
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils import PROJECT_ROOT, ensure_dirs, load_config


def _monsoon_rainfall(day_of_year: int, base: float, rng: np.random.Generator) -> float:
    """Bell-curve rainfall centered on mid-August (DOY ~230)."""
    peak = 230
    seasonal = base * np.exp(-0.5 * ((day_of_year - peak) / 45) ** 2)
    noise = rng.gamma(2.0, base * 0.15)
    return max(0.0, seasonal + noise)


def _cyclone_shock(date: pd.Timestamp, district: str) -> float:
    """Historical cyclone impact multipliers on rainfall/incidents."""
    shocks = {
        (pd.Timestamp("2019-05-03"), "Puri"): 3.5,
        (pd.Timestamp("2019-05-03"), "Jagatsinghpur"): 2.8,
        (pd.Timestamp("2019-05-03"), "Kendrapara"): 2.5,
        (pd.Timestamp("2020-05-20"), "Balasore"): 2.2,
        (pd.Timestamp("2020-05-20"), "Bhadrak"): 2.4,
        (pd.Timestamp("2021-05-26"), "Balasore"): 1.8,
        (pd.Timestamp("2021-05-26"), "Bhadrak"): 2.0,
        (pd.Timestamp("2023-10-23"), "Balasore"): 1.6,
        (pd.Timestamp("2023-10-23"), "Bhadrak"): 1.7,
    }
    multiplier = 1.0
    for (shock_date, dist), m in shocks.items():
        days_diff = abs((date - shock_date).days)
        if dist == district and days_diff <= 14:
            decay = np.exp(-days_diff / 5)
            multiplier = max(multiplier, 1.0 + (m - 1.0) * decay)
    return multiplier


def _affected_population(
    rainfall_mm: float,
    river_gauge_m: float,
    flood_prone_pct: float,
    population: int,
    incidents: int,
) -> int:
    """Estimate daily affected population from hazard signals."""
    rain_factor = min(1.0, rainfall_mm / 120.0)
    river_factor = min(1.0, max(0.0, (river_gauge_m - 4.5) / 2.5))
    incident_factor = min(1.0, incidents / 8.0)
    severity = 0.45 * rain_factor + 0.35 * river_factor + 0.20 * incident_factor
    affected_frac = severity * flood_prone_pct
    return int(population * affected_frac)


def generate_synthetic_data(config: dict | None = None) -> pd.DataFrame:
    cfg = config or load_config()
    rng = np.random.default_rng(42)

    start = pd.Timestamp(cfg["data"]["start_date"])
    end = pd.Timestamp(cfg["data"]["end_date"])
    dates = pd.date_range(start, end, freq="D")
    norms = cfg["sphere_norms"]
    resources = cfg["resources"]
    rows: list[dict] = []

    for district in cfg["districts"]:
        name = district["name"]
        pop = district["population"]
        flood_pct = district["flood_prone_pct"]
        road_acc = district["road_accessibility"]
        base_rain = 8.0 + flood_pct * 20

        river_base = 4.0 + flood_pct * 2.5
        incident_base = 0.5 + flood_pct * 3

        for dt in dates:
            doy = dt.dayofyear
            shock = _cyclone_shock(dt, name)
            rainfall = _monsoon_rainfall(doy, base_rain, rng) * shock

            river_gauge = river_base + 0.04 * rainfall + rng.normal(0, 0.15)
            river_gauge = max(3.0, river_gauge)

            incidents = max(
                0,
                int(rng.poisson(incident_base * shock) + (1 if rainfall > 80 else 0)),
            )

            affected = _affected_population(
                rainfall, river_gauge, flood_pct, pop, incidents
            )

            record = {
                "date": dt,
                "district": name,
                "lat": district["lat"],
                "lon": district["lon"],
                "population": pop,
                "road_accessibility": road_acc,
                "flood_prone_pct": flood_pct,
                "rainfall_mm": round(rainfall, 2),
                "river_gauge_m": round(river_gauge, 2),
                "flood_incidents": incidents,
                "affected_population": affected,
            }

            for res in resources:
                daily_norm = norms[res]
                demand = affected * daily_norm
                if res == "medical_kits":
                    demand *= 1.0 + (0.3 if incidents > 3 else 0.0)
                record[res] = max(0, int(round(demand)))

            rows.append(record)

    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["district", "date"]).reset_index(drop=True)


def fill_data_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Handle missing values common in remote districts:
    - Forward-fill sensor readings up to 3 days
    - Linear interpolate short gaps
    - District median for remaining gaps
    """
    df = df.copy()
    sensor_cols = ["rainfall_mm", "river_gauge_m", "flood_incidents"]

    filled_parts = []
    for district, grp in df.groupby("district"):
        g = grp.sort_values("date").copy()
        for col in sensor_cols:
            g[col] = g[col].ffill(limit=3)
            g[col] = g[col].interpolate(method="linear", limit=5)
            g[col] = g[col].fillna(g[col].median())
        filled_parts.append(g)

    return pd.concat(filled_parts, ignore_index=True)


def build_dataset(config: dict | None = None) -> pd.DataFrame:
    cfg = config or load_config()
    df = generate_synthetic_data(cfg)
    df = fill_data_gaps(df)
    return df


def save_raw_data(output_path: str | Path | None = None) -> Path:
    cfg = load_config()
    out = Path(output_path or PROJECT_ROOT / cfg["paths"]["raw_data"])
    ensure_dirs(out.parent)
    df = build_dataset(cfg)
    df.to_csv(out, index=False)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate district daily dataset")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()
    path = save_raw_data(args.output)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
