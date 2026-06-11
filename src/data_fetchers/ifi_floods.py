"""
India Flood Inventory-Impacts (IFI-Impacts) — IMD-sourced flood events 1967–2023.

Dataset: https://doi.org/10.5281/zenodo.11069835
License: CC BY 4.0
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from src.data_fetchers.district_aliases import DISTRICT_ALIASES, district_mentioned
from src.utils import PROJECT_ROOT, ensure_dirs

IFI_URL = "https://zenodo.org/api/records/11069835/files/IndiaFloodInventory.csv/content"
CACHE_PATH = PROJECT_ROOT / "data" / "raw" / "external" / "IndiaFloodInventory.csv"


def download_ifi_inventory(force_refresh: bool = False) -> Path:
    ensure_dirs(CACHE_PATH.parent)
    if CACHE_PATH.exists() and not force_refresh:
        return CACHE_PATH

    resp = requests.get(IFI_URL, timeout=180)
    resp.raise_for_status()
    CACHE_PATH.write_bytes(resp.content)
    return CACHE_PATH


def _parse_ifi_date(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, format="%d/%m/%y %H:%M", errors="coerce")


def _parse_displaced(value) -> float:
    if pd.isna(value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return 0.0


def expand_flood_events_to_daily(
    start: pd.Timestamp,
    end: pd.Timestamp,
    districts: list[str],
    force_refresh: bool = False,
) -> pd.DataFrame:
    """
    Expand IFI flood events into daily district-level incident counts
    and displaced-person estimates.
    """
    path = download_ifi_inventory(force_refresh)
    events = pd.read_csv(path)

    events["start"] = _parse_ifi_date(events["Start Date"])
    events["end"] = _parse_ifi_date(events["End Date"])
    events["duration"] = events["Duration(Days)"].fillna(1).clip(lower=1)
    events["displaced"] = events["Human Displaced"].apply(_parse_displaced)

    # Odisha-related events (State column or districts list)
    odisha_mask = events["State"].astype(str).str.contains(
        "Odisha|Orissa", case=False, na=False
    )
    events = events[odisha_mask & events["start"].notna()].copy()

    dates = pd.date_range(start, end, freq="D")
    rows: list[dict] = []

    for district in districts:
        aliases = DISTRICT_ALIASES[district]
        for dt in dates:
            active = events[
                (events["start"] <= dt)
                & (events["end"] >= dt)
                & events["Districts"].apply(lambda x: district_mentioned(x, district))
            ]
            incident_count = len(active)
            displaced = 0.0
            for _, ev in active.iterrows():
                dur = max(1, int(ev["duration"]))
                displaced += ev["displaced"] / dur

            rows.append(
                {
                    "date": dt,
                    "district": district,
                    "flood_incidents": incident_count,
                    "ifi_displaced": displaced,
                }
            )

    return pd.DataFrame(rows)
