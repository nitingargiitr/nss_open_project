# Pitch Deck
## Forecasting Flood Relief Before the Flood — Coastal Odisha

**Challenge 1.2 | AI & Intelligent Systems track**

> Slide-by-slide outline (markdown). Each `---` is one slide. Speaker notes in
> *italics*. Convert to PPTX/Google Slides as needed; all numbers trace to the
> repo (`scripts/financial_model.py`, `models/metrics.json`).

---

### Slide 1 — Title

# Forecasting Flood Relief *Before* the Flood
### Predictive resource allocation for coastal Odisha
*NSS Open Project · Challenge 1.2 · AI & Intelligent Systems*

*Hook: "We can't stop the flood. We can stop the relief from arriving late."*

---

### Slide 2 — The Problem

- Odisha is India's most flood- and cyclone-exposed coast.
- Relief today is **reactive** — procurement starts *after* impact.
- The first **48–72 hours** — when need peaks — are lost.
- Consequence: **late delivery, emergency-priced freight, waste, stockouts.**

*Five delta districts, ~8.1M people, hit almost every monsoon.*

---

### Slide 3 — The Insight

Relief demand is **predictable**.

- Floods are driven by **observable, forecastable** signals — rainfall, river
  discharge, historical impact.
- Demand builds over **weeks**, not hours — there is a window to act.
- So: forecast demand per district, **pre-position before impact.**

---

### Slide 4 — The Solution

**Open data → per-district demand forecast → pre-positioning decision.**

- 5 resources: water, rations, tarpaulin, ORS, medical kits.
- 7–30 day horizons, **per district**, with uncertainty bands.
- Every forecast → an action: **PRE-POSITION / STANDBY / MONITOR.**
- Delivered via a planner **dashboard** + a 1-page field **playbook**.

---

### Slide 5 — How It Works

```
ERA5 rainfall ┐
GloFAS discharge ├─► features ─► LightGBM (per horizon) ─► SPHERE norms ─► decision
IMD flood data ┘   (lags, seasonality)                    (per-capita)    + bands
```

- 100% **open data** (ERA5, GloFAS, IMD inventory, Census, SPHERE).
- One command to fetch + train; reproducible end-to-end.

---

### Slide 6 — It's Accurate Where It Counts

| Horizon | Accuracy (MAPE) | |
|---------|-----------------|---|
| **7 days** | **17.4%** | ✅ pre-position |
| **14 days** | **19.8%** | ✅ procurement |
| 21 days | 21.3% | monitor |
| 30 days | 23.2% | monitor |

*Honest numbers: real data, leakage-free hold-out. The 7- & 14-day operational
windows beat the <20% target.*

---

### Slide 7 — Demand Is Uneven (why district-level matters)

7-day forecast, affected population:

- **Balasore ~1.52M** ████████████
- Kendrapara ~0.94M ███████
- Bhadrak ~0.17M █
- Jagatsinghpur ~0.14M █
- Puri ~0.12M █

*A >12× spread. Flat state-level allocation gets it wrong on both ends.*

---

### Slide 8 — The Money

Per major event, across 5 districts:

| | Reactive | **Predictive** |
|--|---------:|---------------:|
| Total cost | ₹24.3 cr | **₹18.3 cr** |

- **Saves ~₹5.96 cr per event** (logistics premium + waste avoided).
- **~₹11.8 cr net per year**, against a ₹12 lakh/year system cost.
- **ROI ≈ 99×.** Pays for itself within a single event.

*We don't claim to reduce how much aid is needed — only to deliver it far more efficiently.*

---

### Slide 9 — Honest About Limits

- Demand is **modelled** (hazard → affected → SPHERE norms), not yet metered.
- Long horizons (21–30 d) carry real uncertainty → flagged **MONITOR**.
- **The fix is the roadmap:** partner with an NGO/OSDMA for real dispatch records.

*Credibility is the pitch: we show the caveats, not hide them.*

---

### Slide 10 — Roadmap

- **Now:** pilot — 5 districts, dashboard, playbook, financial model. ✅
- **Phase 1:** NGO/OSDMA partner → ground-truth demand, field validation.
- **Phase 2:** live deployment, daily refresh, IMD-linked alerts.
- **Phase 3:** scale to all of coastal Odisha → other states.

---

### Slide 11 — The Ask

To move from prototype to impact, we need:

1. **A validation partner** (NGO / OSDMA) with relief-dispatch records.
2. A **single monsoon season** to validate live.
3. Modest hosting (~₹12 lakh/year — recovered many times over per event).

*One pilot season is all it takes to prove ₹11.8 cr/year of avoidable cost.*

---

### Slide 12 — Close

# Relief that arrives **before** the water.
### Open data. Honest models. Decisions, not dashboards.

*Repo: model + dashboard + playbook + financial model, all reproducible today.*

---

*Companion documents: [Problem Analysis](problem_analysis.md) ·
[Solution Framework](solution_framework.md) · [Financial Model](financial_model.md) ·
[Resource Allocation Playbook](resource_allocation_playbook.md)*
