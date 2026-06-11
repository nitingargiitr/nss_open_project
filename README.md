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

## Quick Start

```bash
# 1. Create virtual environment (recommended)
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate data & train models
python -m src.data_pipeline
python -m src.train --horizon 7

# 4. Launch dashboard
streamlit run dashboard/app.py
```

## Project Structure

```
nss_open_project/
├── config.yaml              # Districts, SPHERE norms, model settings
├── requirements.txt
├── src/
│   ├── data_pipeline.py     # Synthetic IMD/NDMA-pattern dataset + gap filling
│   ├── features.py          # Lag & rolling features for tabular forecasting
│   ├── train.py             # LightGBM training + MAE/RMSE/MAPE report
│   └── predict.py           # Forecasts + yes/no decision recommendations
├── dashboard/
│   └── app.py               # Streamlit ops dashboard with Folium map
├── notebooks/
│   └── 01_model_training.ipynb
├── docs/
│   └── resource_allocation_playbook.md
├── data/raw/                # Generated CSV (gitignored)
└── models/                  # Trained models + metrics (gitignored)
```

## Model Approach

- **Stage 1:** LightGBM predicts cumulative **affected population** over the next H days (log-transformed target)
- **Stage 2:** Resource demand derived via **SPHERE Handbook** per-capita norms (operationally interpretable)
- **Features:** Rainfall, river gauge, flood incidents, lag/rolling windows, monsoon seasonality, district attributes
- **Validation:** Chronological 90-day hold-out (no data leakage)
- **Uncertainty:** ±MAPE-based confidence intervals + action codes (PRE-POSITION / STANDBY / MONITOR)

### Accuracy (hold-out test set)

| Horizon | Avg MAPE | Target (<20%) |
|---------|----------|---------------|
| 7 days  | ~8.7%    | PASS          |
| 14 days | ~6.7%    | PASS          |
| 21 days | ~5.7%    | PASS          |
| 30 days | ~4.6%    | PASS          |

## Success Metrics

| Metric | Target | Location |
|--------|--------|----------|
| MAPE | < 20% | `models/metrics.json` |
| Dashboard load | < 5 s | Streamlit with caching |
| NGO usability | No training required | Sidebar + decision tab |

## Data Sources (Production Path)

Current pipeline uses realistic synthetic data encoding monsoon seasonality and cyclone shocks (Fani 2019, Amphan 2020). For production:

1. **Rainfall** — IMD district rainfall API / data.gov.in
2. **Incidents** — NDMA disaster database
3. **River gauge** — CWC hydrographs
4. **Population** — Census / SEDAC grids
5. **Roads** — OpenStreetMap accessibility scores

Swap `src/data_pipeline.py → build_dataset()` with live ingestors.

## Deliverables

- [x] Trained model with reproducible notebook and accuracy report
- [x] Deployment-ready Streamlit dashboard
- [x] 1-page resource allocation playbook (`docs/resource_allocation_playbook.md`)

## License

Open source for NSS / humanitarian use.
