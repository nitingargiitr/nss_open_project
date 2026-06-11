"""
Build district-level daily dataset from real open data sources.

Sources:
- Rainfall: Open-Meteo ERA5 reanalysis (aligned with IMD grid patterns)
- River discharge: Open-Meteo GloFAS v4 (CWC/global hydrology model)
- Flood events: IFI-Impacts / IMD India Flood Inventory (Zenodo)
- Population & district attributes: Census 2011 via config.yaml
- Resource demand: SPHERE Handbook norms × affected population
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_fetchers.ifi_floods import expand_flood_events_to_daily
from src.data_fetchers.open_meteo import fetch_all_districts
from src.utils import PROJECT_ROOT, ensure_dirs, load_config


def _affected_population(
    rainfall_mm: float,
    river_discharge_m3s: float,
    flood_prone_pct: float,
    population: int,
    incidents: int,
    ifi_displaced: float,
) -> int:
    """
    Estimate daily affected population from real hazard signals.
    Uses IFI displaced counts when available; otherwise rainfall + discharge model.
    """
    if ifi_displaced > 0:
        return int(min(population, ifi_displaced))

    rain_factor = min(1.0, rainfall_mm / 100.0)
    river_factor = min(1.0, river_discharge_m3s / 4.0)
    incident_factor = min(1.0, incidents / 2.0)
    severity = 0.40 * rain_factor + 0.35 * river_factor + 0.25 * incident_factor
    affected_frac = severity * flood_prone_pct
    return int(population * affected_frac)


def build_real_dataset(config: dict | None = None, force_refresh: bool = False) -> pd.DataFrame:
    cfg = config or load_config()
    start = pd.Timestamp(cfg["data"]["start_date"])
    end = pd.Timestamp(cfg["data"]["end_date"])
    districts_cfg = cfg["districts"]
    district_names = [d["name"] for d in districts_cfg]
    norms = cfg["sphere_norms"]
    resources = cfg["resources"]

    climate = fetch_all_districts(
        districts_cfg,
        start_date=start.strftime("%Y-%m-%d"),
        end_date=end.strftime("%Y-%m-%d"),
        force_refresh=force_refresh,
    )
    floods = expand_flood_events_to_daily(
        start, end, district_names, force_refresh=force_refresh
    )

    df = climate.merge(floods, on=["date", "district"], how="left")
    df["flood_incidents"] = df["flood_incidents"].fillna(0).astype(int)
    df["ifi_displaced"] = df["ifi_displaced"].fillna(0.0)

    static = {d["name"]: d for d in districts_cfg}
    rows: list[dict] = []

    for _, row in df.iterrows():
        dist = row["district"]
        meta = static[dist]
        pop = meta["population"]
        flood_pct = meta["flood_prone_pct"]

        affected = _affected_population(
            row["rainfall_mm"],
            row["river_discharge_m3s"],
            flood_pct,
            pop,
            int(row["flood_incidents"]),
            float(row["ifi_displaced"]),
        )

        record = {
            "date": row["date"],
            "district": dist,
            "lat": meta["lat"],
            "lon": meta["lon"],
            "population": pop,
            "road_accessibility": meta["road_accessibility"],
            "flood_prone_pct": flood_pct,
            "rainfall_mm": round(float(row["rainfall_mm"]), 2),
            "river_discharge_m3s": round(float(row["river_discharge_m3s"]), 2),
            "flood_incidents": int(row["flood_incidents"]),
            "affected_population": affected,
        }

        incidents = int(row["flood_incidents"])
        for res in resources:
            daily_norm = norms[res]
            demand = affected * daily_norm
            if res == "medical_kits" and incidents > 0:
                demand *= 1.0 + min(0.3, 0.1 * incidents)
            record[res] = max(0, int(round(demand)))

        rows.append(record)

    out = pd.DataFrame(rows)
    out["date"] = pd.to_datetime(out["date"])
    return out.sort_values(["district", "date"]).reset_index(drop=True)


def fill_data_gaps(df: pd.DataFrame) -> pd.DataFrame:
    """
    Handle missing values common in remote districts:
    - Forward-fill sensor readings up to 3 days
    - Linear interpolate short gaps
    - District median for remaining gaps
    """
    df = df.copy()
    sensor_cols = ["rainfall_mm", "river_discharge_m3s", "flood_incidents"]

    filled_parts = []
    for district, grp in df.groupby("district"):
        g = grp.sort_values("date").copy()
        for col in sensor_cols:
            g[col] = g[col].ffill(limit=3)
            g[col] = g[col].interpolate(method="linear", limit=5)
            g[col] = g[col].fillna(g[col].median())
        filled_parts.append(g)

    return pd.concat(filled_parts, ignore_index=True)


def build_dataset(config: dict | None = None, force_refresh: bool = False) -> pd.DataFrame:
    cfg = config or load_config()
    df = build_real_dataset(cfg, force_refresh=force_refresh)
    return fill_data_gaps(df)


def save_raw_data(
    output_path: str | Path | None = None,
    force_refresh: bool = False,
) -> Path:
    cfg = load_config()
    out = Path(output_path or PROJECT_ROOT / cfg["paths"]["raw_data"])
    ensure_dirs(out.parent)
    df = build_dataset(cfg, force_refresh=force_refresh)
    df.to_csv(out, index=False)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch real data and build district dataset")
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download from Open-Meteo and Zenodo",
    )
    args = parser.parse_args()
    path = save_raw_data(args.output, force_refresh=args.refresh)
    print(f"Saved {path} ({len(pd.read_csv(path)):,} rows)")


if __name__ == "__main__":
    main()
