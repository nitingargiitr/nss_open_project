"""
Fetch daily rainfall and river discharge from Open-Meteo (ERA5 / GloFAS).

Sources:
- Rainfall: https://open-meteo.com/en/docs/historical-weather-api (ERA5 reanalysis)
- River discharge: https://open-meteo.com/en/docs/flood-api (GloFAS v4)

No API key required. Data cached locally after first download.
"""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import requests

from src.utils import PROJECT_ROOT, ensure_dirs

CACHE_DIR = PROJECT_ROOT / "data" / "raw" / "external" / "open_meteo"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"


def _cache_path(district: str, start: str, end: str) -> Path:
    safe = district.lower().replace(" ", "_")
    return CACHE_DIR / f"{safe}_{start}_{end}.csv"


def fetch_district_climate(
    district: str,
    lat: float,
    lon: float,
    start_date: str,
    end_date: str,
    force_refresh: bool = False,
) -> pd.DataFrame:
    """Return daily rainfall (mm) and river discharge (m³/s) for one district."""
    ensure_dirs(CACHE_DIR)
    cache = _cache_path(district, start_date, end_date)

    if cache.exists() and not force_refresh:
        df = pd.read_csv(cache, parse_dates=["date"])
        return df

    # ERA5 daily precipitation
    rain_params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "precipitation_sum",
        "timezone": "Asia/Kolkata",
    }
    rain_resp = requests.get(ARCHIVE_URL, params=rain_params, timeout=120)
    rain_resp.raise_for_status()
    rain_daily = rain_resp.json()["daily"]

    time.sleep(0.3)  # polite rate limiting

    # GloFAS river discharge (hydrological proxy for flood risk)
    flood_params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date,
        "end_date": end_date,
        "daily": "river_discharge",
        "timezone": "Asia/Kolkata",
    }
    flood_resp = requests.get(FLOOD_URL, params=flood_params, timeout=120)
    flood_resp.raise_for_status()
    flood_daily = flood_resp.json()["daily"]

    df = pd.DataFrame(
        {
            "date": pd.to_datetime(rain_daily["time"]),
            "district": district,
            "rainfall_mm": rain_daily["precipitation_sum"],
            "river_discharge_m3s": flood_daily["river_discharge"],
        }
    )
    df["rainfall_mm"] = df["rainfall_mm"].fillna(0.0).clip(lower=0)
    df["river_discharge_m3s"] = df["river_discharge_m3s"].fillna(0.0).clip(lower=0)

    df.to_csv(cache, index=False)
    return df


def fetch_all_districts(
    districts: list[dict],
    start_date: str,
    end_date: str,
    force_refresh: bool = False,
) -> pd.DataFrame:
    frames = []
    for d in districts:
        frames.append(
            fetch_district_climate(
                district=d["name"],
                lat=d["lat"],
                lon=d["lon"],
                start_date=start_date,
                end_date=end_date,
                force_refresh=force_refresh,
            )
        )
    return pd.concat(frames, ignore_index=True)
