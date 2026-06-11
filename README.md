# Challenge 1.2 — Predictive Analytics for Disaster Resource Allocation

**Use case:** Flood-relief kit demand forecasting for coastal Odisha districts  
**Track:** AI & Intelligent Systems (NSS Open Project)

## Problem

NGOs and district disaster authorities in India often deploy relief supplies reactively. This project forecasts demand for five critical resources over 7–30 days so supplies can be **pre-positioned 48 hours before floods**, cutting delivery cost and improving coverage.

## Districts Covered

Puri, Kendrapara, Balasore, Jagatsinghpur, Bhadrak (coastal Odisha)

## Resources Forecasted

| Resource | Unit |
|----------|------|
| Medical kits | kits |
| Dry rations | kg |
| Tarpaulin | sheets |
| ORS | packets |
| Drinking water | liters |

## Real Data Sources

| Variable | Source | License |
|----------|--------|---------|
| Daily rainfall | [Open-Meteo ERA5](https://open-meteo.com/en/docs/historical-weather-api) reanalysis at district centroids | CC BY 4.0 |
| River discharge | [Open-Meteo GloFAS v4](https://open-meteo.com/en/docs/flood-api) hydrological model | CC BY 4.0 |
| Flood events & displaced | [IFI-Impacts / IMD](https://doi.org/10.5281/zenodo.11069835) India Flood Inventory (1967–2023) | CC BY 4.0 |
| Population | Census of India 2011 (district totals in `config.yaml`) | Public |
| Resource norms | SPHERE Handbook minimum standards | Public |

Data is **downloaded automatically** on first run and cached in `data/raw/external/`.

## Quick Start

```bash
# 1. Create virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate        # Windows

# 2. Install dependencies (needs internet for first data fetch)
pip install -r requirements.txt

# 3. Fetch real data & train models (~2–5 min first time)
python -m src.data_pipeline
python -m src.train

# 4. Launch dashboard
streamlit run dashboard/app.py
```

Re-download fresh data: `python -m src.data_pipeline --refresh`

## Project Structure

```
nss_open_project/
├── config.yaml
├── src/
│   ├── data_pipeline.py          # Merges real sources → daily district dataset
│   ├── data_fetchers/
│   │   ├── open_meteo.py         # ERA5 rainfall + GloFAS river discharge
│   │   └── ifi_floods.py         # IMD flood inventory (Zenodo)
│   ├── features.py
│   ├── train.py
│   └── predict.py
├── dashboard/app.py
├── notebooks/01_model_training.ipynb
└── docs/resource_allocation_playbook.md
```

## Model Approach

- **Stage 1:** LightGBM predicts cumulative **affected population** over the next H days
- **Stage 2:** Resource demand derived via **SPHERE Handbook** per-capita norms
- **Features:** Real rainfall, river discharge, IMD flood incidents, lags, seasonality
- **Validation:** Chronological train / 90-day validation / 90-day test split (no test leakage)
- **Uncertainty:** ±MAPE confidence bands + PRE-POSITION / STANDBY / MONITOR actions

### Accuracy on real data (hold-out test set)

| Horizon | Avg MAPE | Target (<20%) |
|---------|----------|---------------|
| 7 days  | 17.4%    | PASS          |
| 14 days | 19.8%    | PASS          |
| 21 days | 21.3%    | Review        |
| 30 days | 23.2%    | Review        |

The **7- and 14-day horizons** meet the <20% accuracy target and cover the primary pre-positioning window (≥48h lead time before floods). The 21- and 30-day horizons carry higher uncertainty — inherent to multi-week flood-impact forecasting — and the dashboard flags these as MONITOR when confidence is low.

Run `python -m src.train` to regenerate metrics in `models/metrics.json`.

## Deliverables

- [x] Trained model with reproducible notebook and accuracy report
- [x] Deployment-ready Streamlit dashboard
- [x] 1-page resource allocation playbook

## License

Open source for NSS / humanitarian use. Attribute Open-Meteo and IFI-Impacts (CC BY 4.0) when publishing.
