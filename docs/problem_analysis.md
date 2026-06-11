# Problem Analysis Report
## Predictive Analytics for Disaster Resource Allocation — Coastal Odisha Floods

**Challenge 1.2 | AI & Intelligent Systems track**

---

## 1. Problem Statement

Relief supplies for floods in coastal Odisha are mobilised **reactively** — after
water levels rise and damage is visible. By the time demand is assessed and
procurement/logistics are triggered, the first 48–72 hours (when needs are most
acute) have already passed. The result is a recurring cycle of **late delivery,
emergency-priced logistics, mismatched quantities, and avoidable waste**.

This project asks: *can demand for the five most critical relief resources be
forecast 7–30 days ahead, per district, accurately enough to pre-position
supplies before impact?*

## 2. Context: Why Coastal Odisha

Odisha is India's most cyclone- and flood-exposed coastal state, repeatedly hit
by Bay of Bengal systems (Phailin 2013, Fani 2019, Amphan 2020, Yaas 2021) and
recurrent monsoon flooding of the Mahanadi, Brahmani and Baitarani deltas. The
five districts in scope — **Puri, Kendrapara, Balasore, Jagatsinghpur, Bhadrak**
— are low-lying delta/coastal blocks with a combined population of ~8.1 million
(Census 2011) and high flood-prone fractions (28–52% by district).

Odisha is also where a forecasting tool can pay off most: the state already runs
a world-recognised early-warning and evacuation system through **OSDMA**, so the
institutional appetite for data-driven pre-positioning exists — the missing piece
is *demand-side* forecasting for relief commodities, not hazard warning.

## 3. Stakeholders

| Stakeholder | Role | Pain point addressed |
|-------------|------|----------------------|
| District disaster cells / Collectors | Local response authority | Need per-district demand numbers, not state aggregates |
| OSDMA / OSDMA warehouses | State coordination & stockpiles | Where and how much to pre-position |
| Relief NGOs & consortia | Last-mile distribution | Procurement lead time, avoiding stockouts |
| Donors / funders | Finance relief | Want cost efficiency and accountability |
| Affected communities | End beneficiaries | Faster, right-sized relief |

## 4. Current Approach and Its Failure Modes

1. **Reactive trigger.** Procurement starts after impact assessment, losing the
   critical 48–72h window.
2. **Emergency logistics premium.** Last-minute freight (expedited road / airlift)
   costs far more than planned, pre-positioned movement.
3. **Quantity mismatch.** Without a demand estimate, agencies either over-procure
   (waste, spoilage of perishables like ORS and water) or under-procure (stockouts).
4. **State-level, not district-level.** Aggregate planning misses that need is
   highly uneven across districts (see §6).
5. **No uncertainty signal.** Planners get point guesses, not confidence bands, so
   risk cannot be managed.

## 5. Root-Cause Analysis

| Symptom | Root cause |
|---------|-----------|
| Late dispatch | No forward demand signal; planning waits for ground assessment |
| Cost overruns | Emergency freight + duplicate procurement |
| Waste | Blind over-buffering of perishables |
| Inequitable coverage | Planning granularity coarser than where need varies |

The common root cause is the **absence of a quantified, per-district, forward-looking
demand estimate** linked to hazard signals (rainfall, river discharge, historical
flood impact).

## 6. The Variability That Makes Forecasting Worthwhile

Demand is far from uniform. A representative 7-day forecast across the five
districts (from the trained model) shows cumulative affected population ranging
from ~118k (Puri) to ~1.52M (Balasore) — a **>12× spread**. Flat, state-level
allocation therefore systematically over-serves some districts and under-serves
others. Per-district forecasting directly targets this gap.

## 7. Why Predictive Analytics (vs. simpler heuristics)

- Hazard drivers (rainfall, river discharge) are **observable and forecastable**,
  and are strongly linked to relief demand.
- Demand has **lead time structure** — multi-week build-up of monsoon/flood
  conditions — that a time-series model can exploit but a fixed rule cannot.
- A model can attach **uncertainty bands**, turning a forecast into a defensible
  pre-position / standby / monitor decision.

## 8. Scope and Constraints

**In scope:** 5 coastal Odisha districts; 5 resources (medical kits, dry rations,
tarpaulin, ORS, drinking water); 7–30 day horizons; open data only.

**Constraints:**
- **Open data only** — ERA5 rainfall, GloFAS discharge, IMD flood inventory,
  Census 2011, SPHERE norms (no proprietary feeds).
- **Demand is modelled, not metered** — there is no ground-truth daily relief-
  demand series, so affected population is estimated from hazard signals and
  converted to resources via SPHERE norms. This is an honest limitation
  (see §9) and the reason resource forecasts move together.
- **Longer horizons are inherently uncertain** — 21–30 day flood-impact forecasts
  carry irreducible error from unknowable future weather.

## 9. Known Limitation: Demand is Derived, Not Observed

Resource demand = affected population × SPHERE per-capita norm. Affected
population is itself estimated (from rainfall, discharge, flood incidents, and —
on the 52 historical event-days where it exists — IMD displaced counts). The
system is therefore best understood as a **single-target hazard-to-affected
forecaster with a deterministic resource layer**. This is appropriate for
planning and fully transparent, but it means accuracy at the resource level
mirrors the affected-population accuracy. Closing this gap requires real relief-
dispatch records from an NGO/OSDMA partner — a clear next step (see Solution
Framework).

## 10. Success Criteria

| Criterion | Target | Status |
|-----------|--------|--------|
| Forecast accuracy (operational horizons) | < 20% MAPE at 7 & 14 days | ✅ 17.4% / 19.8% |
| Per-district granularity | All 5 districts | ✅ |
| Actionable output | Pre-position / standby / monitor with bands | ✅ (dashboard + playbook) |
| Reproducibility | One-command fetch + train | ✅ |
| Cost case | Positive ROI vs reactive | ✅ (see Financial Model) |

---

*Companion documents: [Solution Framework](solution_framework.md) ·
[Financial Model](financial_model.md) · [Resource Allocation Playbook](resource_allocation_playbook.md) ·
[Data Sources](DATA_SOURCES.md)*
