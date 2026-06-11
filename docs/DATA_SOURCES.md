# Data Sources & Attribution

## 1. Daily Rainfall (`rainfall_mm`)

- **Provider:** Open-Meteo Historical Weather API (ERA5 reanalysis)
- **URL:** https://open-meteo.com/en/docs/historical-weather-api
- **Resolution:** Daily `precipitation_sum` at district centroid (lat/lon from config)
- **Period:** 2018-01-01 to 2024-12-31
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) — attribute Open-Meteo

ERA5 is the standard global reanalysis used when IMD station data is sparse in remote coastal blocks.

## 2. River Discharge (`river_discharge_m3s`)

- **Provider:** Open-Meteo Flood API (GloFAS v4)
- **URL:** https://open-meteo.com/en/docs/flood-api
- **Use:** Hydrological flood-risk proxy at district centroid
- **License:** CC BY 4.0 — attribute Open-Meteo

For production, replace with CWC gauge data from [India-WRIS](https://www.indiawris.gov.in) where station coverage exists.

## 3. Flood Events (`flood_incidents`, `ifi_displaced`)

- **Provider:** India Flood Inventory-Impacts (IFI-Impacts)
- **Source agency:** Indian Meteorological Department (IMD)
- **DOI:** https://doi.org/10.5281/zenodo.11069835
- **Maintainer:** HydroSense Lab, IIT Delhi
- **License:** CC BY 4.0

Events are expanded to daily district-level incident counts. District name aliases handle spelling variants (e.g. `Baleshwar` → Balasore, `Jagatsinghapur` → Jagatsinghpur).

## 4. Population & Static Attributes

- **Population:** Census of India 2011 district totals (configured in `config.yaml`)
- **Flood-prone % / road accessibility:** Literature-based district estimates for coastal Odisha

## 5. Resource Demand (derived)

- **Norms:** SPHERE Handbook minimum humanitarian standards
- **Method:** `affected_population × per-capita norm` per resource per day

## Cache Locations

| File | Path |
|------|------|
| Open-Meteo per district | `data/raw/external/open_meteo/` |
| IFI flood inventory | `data/raw/external/IndiaFloodInventory.csv` |
| Merged dataset | `data/raw/district_daily.csv` |

Refresh: `python -m src.data_pipeline --refresh`
