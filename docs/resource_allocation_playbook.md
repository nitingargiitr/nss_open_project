# Resource Allocation Playbook
## Odisha Coastal Flood Relief — 1-Page Operational Guide

**Audience:** NGO operations managers, district disaster cell coordinators  
**Forecast horizon:** 7–30 days | **Districts:** Puri, Kendrapara, Balasore, Jagatsinghpur, Bhadrak

---

### 1. When to Open the Dashboard
| Trigger | Action |
|---------|--------|
| IMD issues heavy-rain / cyclone alert for Odisha coast | Open dashboard daily until alert clears |
| River gauge crosses warning level in any target district | Check 7-day forecast for all 5 districts |
| Routine planning (non-emergency) | Review 14–30 day forecast every Monday |

### 2. Reading the Forecast
- **Forecast** = expected total demand over the selected horizon (not daily rate).
- **Low–High range** = uncertainty band from model error (MAPE). Wider band → less confidence.
- **Action codes:**
  - **PRE-POSITION** — Move supplies to district hub within **48 hours**.
  - **STANDBY** — Keep regional warehouse stock ready; no dispatch yet.
  - **MONITOR** — High uncertainty; maintain buffer stock and re-check daily with IMD alerts.
  - **NO ACTION** — Routine stock levels are sufficient.

### 3. Supply Pre-Positioning Checklist (PRE-POSITION)
1. Confirm road accessibility score in dashboard (Kendrapara often lowest).
2. Pre-position in this order: **drinking water → ORS → dry rations → tarpaulin → medical kits**.
3. Use **upper bound** of forecast for procurement quantity (conservative).
4. Notify district partner NGO and share district-level PDF export.
5. Re-run forecast after every IMD bulletin (typically 6-hourly during events).

### 4. SPHERE Norms Reference (per affected person / day)
| Resource | Norm |
|----------|------|
| Drinking water | 15 L |
| Dry rations | 0.45 kg (~2,100 kcal) |
| ORS packets | 0.1 (surge periods) |
| Tarpaulin | 1 sheet / 25 persons |
| Medical kit | 1 kit / 50 persons |

### 5. Handling Data Gaps
Remote districts may have missing rainfall or river-gauge readings. The pipeline forward-fills up to 3 days and interpolates short gaps. If a district shows **MONITOR** with stale data (>3 days), weight IMD district rainfall forecast over model output until sensors recover.

### 6. Escalation Matrix
| Condition | Escalate to |
|-----------|-------------|
| PRE-POSITION for ≥3 districts simultaneously | State OSDMA + NGO consortium lead |
| Forecast upper bound > 2× current warehouse stock | Request inter-state mutual aid |
| Model MAPE > 20% on recent events | Switch to manual SPHERE calculation using IMD affected-population estimates |

### 7. Post-Event Review
Within 72 hours of event closure: compare actual dispatches vs forecast, log variance, and flag districts where error exceeded 25%. Feed findings back to model retraining cycle (monthly).

---

*Validated against SPHERE Handbook minimum standards. Pipeline uses real ERA5 rainfall, GloFAS river discharge, and IMD flood inventory data.*
