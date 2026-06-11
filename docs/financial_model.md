# Financial Model
## Cost-Benefit of Predictive vs. Reactive Flood Relief — Coastal Odisha

**Challenge 1.2 | AI & Intelligent Systems track**

All headline figures below are **reproducible** — they are computed from the
trained model's own forecast and the assumptions in `config.yaml`:

```bash
python -m scripts.financial_model --horizon 7
```

Currency: INR (₹). 1 crore (cr) = ₹10,000,000.

---

## 1. Method in One Paragraph

The model takes the relief quantities the **trained forecaster** predicts for a
major event across all five districts, prices them at per-unit procurement costs,
then compares two operating modes — **predictive** (forecast-driven pre-positioning)
vs. **reactive** (mobilise after impact). The two modes share the same commodity
bill; they differ in **logistics cost** and **waste**, the two levers a forecast
actually moves. The gap between them, annualised over typical event frequency and
netted against the system's running cost, is the return.

## 2. Assumptions (all in `config.yaml`)

### Unit procurement costs (`unit_costs_inr`)

| Resource | Unit cost | Basis |
|----------|----------:|-------|
| Drinking water | ₹0.5 / L | Treated bulk / tanker supply |
| Dry rations | ₹40 / kg | Rice + dal + oil family ration mix |
| ORS | ₹8 / packet | WHO-formula sachet |
| Tarpaulin | ₹450 / sheet | Standard 4×5 m relief tarpaulin |
| Medical kit | ₹500 / kit | Basic first-aid / hygiene kit |

### Scenario levers (`financial_model`)

| Parameter | Predictive | Reactive | Rationale |
|-----------|-----------:|---------:|-----------|
| Logistics (% of commodity value) | 12% | 35% | Pre-positioned standard freight vs. expedited / emergency movement |
| Waste & over-procurement | 5% | 20% | Planned dispatch vs. blind buffering of perishables (water, ORS) |
| Major events / year | 2 | 2 | Typical coastal flood / cyclone responses |
| System cost / year | — | — | ₹12,00,000 (cloud hosting + part-time analyst upkeep) |

> These are **order-of-magnitude planning estimates**, deliberately conservative.
> The logistics premium for emergency humanitarian freight is widely documented to
> run several-fold above planned freight; pre-positioning studies report 30–50%
> response-cost reductions. The model is fully parameterised so a partner can drop
> in their own audited costs.

## 3. Commodity Cost (from the model's 7-day forecast)

| Resource | Forecast quantity | Cost |
|----------|------------------:|-----:|
| Drinking water | 43,310,609 L | ₹2.17 cr |
| Dry rations | 1,299,318 kg | ₹5.20 cr |
| Tarpaulin | 115,495 sheets | ₹5.20 cr |
| Medical kits | 57,748 kits | ₹2.89 cr |
| ORS | 288,739 packets | ₹0.23 cr |
| **Total commodity** | | **₹15.68 cr** |

*(Quantities are the cumulative 7-day demand summed across all five districts in
the current forecast window, which represents a major-flood scenario.)*

## 4. Scenario Comparison (per major event)

| Cost component | Predictive (pre-positioned) | Reactive (emergency) |
|----------------|----------------------------:|---------------------:|
| Commodity | ₹15.68 cr | ₹15.68 cr |
| Logistics | ₹1.88 cr | ₹5.49 cr |
| Waste / over-procurement | ₹0.78 cr | ₹3.14 cr |
| **Total per event** | **₹18.34 cr** | **₹24.30 cr** |

**Saving per event ≈ ₹5.96 cr (~25% of the reactive bill).**

## 5. Annualised Return

| Line | Value |
|------|------:|
| Saving per event | ₹5.96 cr |
| Major events / year | 2 |
| **Gross annual saving** | **₹11.92 cr** |
| System cost / year | ₹0.12 cr |
| **Net annual saving** | **₹11.80 cr** |
| **ROI** | **~99× (≈ 9,800%)** |

The system pays for itself many times over within a **single event** — the running
cost (₹12 lakh/year) is trivial next to the logistics-and-waste savings on a
single multi-district response.

## 6. Where the Value Comes From

- **Logistics premium avoided** — the largest single lever (₹3.6 cr/event). Moving
  supplies on a 48-hour planned schedule instead of emergency freight.
- **Waste avoided** — right-sizing perishables (water, ORS) instead of blind
  over-buffering (₹2.4 cr/event).
- **Not double-counted:** the commodity bill is identical in both modes — we do
  *not* claim the system reduces how much aid is needed, only how efficiently it
  is delivered. This keeps the case honest.

## 7. Sensitivity

The result is robust because the system cost is negligible relative to relief
budgets. Even under pessimistic assumptions:

| Stress test | Effect | Still net-positive? |
|-------------|--------|:-------------------:|
| Halve the logistics/waste gap | Saving ~₹3 cr/event | ✅ |
| One event/year instead of two | Net ~₹5.8 cr/year | ✅ |
| 3× the system cost (₹36 lakh) | Net ~₹11.6 cr/year | ✅ |
| Smaller (typical, not major) event — ¼ the volumes | Saving ~₹1.5 cr/event | ✅ |

The cost case only fails if both the logistics premium and waste differential are
near zero — i.e., if reactive response were already as efficient as planned
pre-positioning, which contradicts field experience.

## 8. Beyond Direct Cost (not monetised here)

The model deliberately excludes harder-to-quantify but real benefits: faster
relief in the critical first 48 hours, fewer stockouts, reduced secondary health
burden, and better donor accountability. Including these would strengthen the
case; we leave them qualitative to keep the headline numbers defensible.

---

*Reproduce: `python -m scripts.financial_model`. Companion documents:
[Problem Analysis](problem_analysis.md) · [Solution Framework](solution_framework.md) ·
[Resource Allocation Playbook](resource_allocation_playbook.md).*
