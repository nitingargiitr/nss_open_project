# Solution Framework & Implementation Plan
## Predictive Flood-Relief Demand Forecasting — Coastal Odisha

**Challenge 1.2 | AI & Intelligent Systems track**

---

## 1. Solution Overview

A district-level forecasting system that turns open hazard data into
**pre-positioning decisions** for five relief resources, 7–30 days ahead, with
uncertainty bands and a clear action code per district.

```
 Open data sources                Forecasting core               Decision layer
 ─────────────────                ────────────────               ──────────────
 ERA5 rainfall        ┐                                          ┌ Per-district
 GloFAS discharge     ├─► data_pipeline ─► features ─► LightGBM ─┤  resource demand
 IMD flood inventory  │     (merge,        (lags,      (per       │  + Low/High band
 Census 2011          │      gap-fill)      rolling,    horizon)  │  + PRE-POSITION /
 SPHERE norms         ┘                     seasonal)             └  STANDBY / MONITOR
                                                                     │
                                                            Streamlit dashboard
                                                            + 1-page playbook
```

## 2. Architecture by Layer

### 2.1 Data layer (`src/data_pipeline.py`, `src/data_fetchers/`)
- **Rainfall** — Open-Meteo ERA5 reanalysis at district centroids.
- **River discharge** — Open-Meteo GloFAS v4 (flood-risk proxy).
- **Flood events & displaced** — IMD India Flood Inventory (Zenodo), expanded to
  daily district incident counts with name-alias matching.
- **Static attributes** — population, flood-prone %, road accessibility (config).
- Cached locally on first fetch; `--refresh` re-downloads.
- Gap handling: forward-fill (≤3 days) → linear interpolation → district median.

### 2.2 Feature layer (`src/features.py`)
- Calendar/seasonality (month, monsoon flag, sin/cos day-of-year).
- Lags (1/3/7/14/30 d) and rolling mean/std (7/14/30 d) of hazard signals.
- **Seasonal-state features** — 60/90-day rolling sums + 14-day EWM capturing the
  slow build-up that drives multi-week demand.
- Stable `district_id` categorical.
- Single shared `engineer_features()` used by both training and inference (no drift).

### 2.3 Model layer (`src/train.py`)
- LightGBM regressor per horizon (7/14/21/30 d), `log1p` target.
- **Honest evaluation:** chronological train / 90-day validation / 90-day test split;
  validation drives early stopping (no test leakage).
- Tuned for generalisation (shallow, regularised trees).

### 2.4 Decision layer (`src/predict.py`)
- Forecast → SPHERE norms → per-resource demand.
- MAPE-based confidence bands → **PRE-POSITION / STANDBY / MONITOR / NO ACTION**.

### 2.5 Delivery layer
- **Streamlit dashboard** (`dashboard/app.py`) for planners.
- **1-page playbook** (`docs/resource_allocation_playbook.md`) for field ops.
- **Financial model** (`scripts/financial_model.py`) for funders.

## 3. Accuracy (leakage-free hold-out)

| Horizon | MAPE | Use |
|---------|-----:|-----|
| 7 days | 17.4% | ✅ Primary pre-positioning window |
| 14 days | 19.8% | ✅ Procurement planning |
| 21 days | 21.3% | Advisory / monitor |
| 30 days | 23.2% | Advisory / monitor |

The 7- and 14-day horizons meet the <20% target; longer horizons carry the
irreducible uncertainty of multi-week flood forecasting and are flagged as
MONITOR when confidence is low.

## 4. Design Principles

1. **Open data only** — fully reproducible, no proprietary dependencies.
2. **Honest over impressive** — real data and a leakage-free split, even though it
   lowered headline accuracy vs. the earlier synthetic prototype.
3. **Decisions, not just predictions** — every forecast maps to an action.
4. **Transparent limitations** — the derived-demand caveat is documented, not hidden.
5. **Configurable** — districts, norms, costs all live in `config.yaml`.

## 5. Phased Implementation / Rollout Plan

### Phase 0 — Pilot (Month 0–2) *(current state)*
- 5 coastal districts, open data, dashboard + playbook + financial model.
- **Goal:** validate forecasts against one historical event with a partner.
- **Exit criterion:** partner agrees forecasts are decision-useful.

### Phase 1 — Ground-truth integration (Month 2–5)
- Onboard an NGO / OSDMA partner to supply **real relief-dispatch records**.
- Replace derived affected-population with observed demand where available →
  breaks the single-target limitation (§9 of Problem Analysis).
- Add district-specific cost data to the financial model.
- **Exit criterion:** resource-level forecasts validated independently of affected
  population.

### Phase 2 — Operational deployment (Month 5–9)
- Scheduled daily data refresh + automated retraining (monthly).
- Alerting hooked to IMD bulletins; dashboard hosted for district cells.
- On-call runbook + escalation matrix (already drafted in the playbook).
- **Exit criterion:** used in a live monsoon season for ≥1 district cluster.

### Phase 3 — Scale-out (Month 9–18)
- Extend to all flood-prone Odisha districts, then other coastal states.
- Add resources/commodities as partners require.
- Integrate with state procurement / warehouse systems.
- **Exit criterion:** multi-district, multi-season track record.

## 6. Risks & Mitigations

| Risk | Mitigation |
|------|-----------|
| Open-data source downtime | Local cache; degrade to last-good + IMD bulletin |
| Model drift after extreme events | Monthly retrain; post-event review in playbook |
| Derived-demand limitation | Phase 1 ground-truth integration |
| Over-reliance on long-horizon forecasts | MONITOR flag + uncertainty bands |
| Adoption / trust | Co-design with OSDMA/NGO; transparent accuracy reporting |

## 7. What Exists Today vs. What's Next

**Done:** real-data pipeline, tuned leakage-free model, decision layer, dashboard,
playbook, problem analysis, financial model, this framework.

**Next:** secure an NGO/OSDMA validation partner (Phase 1) — the single highest-
value step, unlocking ground-truth demand and field validation.

---

*Companion documents: [Problem Analysis](problem_analysis.md) ·
[Financial Model](financial_model.md) · [Resource Allocation Playbook](resource_allocation_playbook.md) ·
[Data Sources](DATA_SOURCES.md)*
