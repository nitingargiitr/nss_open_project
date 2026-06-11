"""
Financial model for the Odisha flood-relief forecasting system.

Compares two operating modes for a major flood response:
  - PREDICTIVE: demand forecast 7 days out, supplies pre-positioned with
    standard freight and minimal spoilage.
  - REACTIVE: response mounted after impact, with an emergency-freight
    premium and higher over-procurement / spoilage waste.

All commodity quantities come from the trained model's own forecast, so the
numbers track the live system. Cost and scenario assumptions live in
config.yaml (`unit_costs_inr`, `financial_model`).

Usage:
    python -m scripts.financial_model [--horizon 7]
"""
from __future__ import annotations

import argparse

import pandas as pd

from src.predict import forecast_resources
from src.utils import load_config


def _inr(x: float) -> str:
    """Format INR with crore (1 cr = 10,000,000) for readability."""
    return f"₹{x:,.0f}  (₹{x / 1e7:.2f} cr)"


def compute(horizon: int = 7, config: dict | None = None) -> dict:
    cfg = config or load_config()
    costs = cfg["unit_costs_inr"]
    fm = cfg["financial_model"]
    resources = cfg["resources"]

    fc = forecast_resources(horizon=horizon, config=cfg)
    qty = fc.groupby("resource")["forecast"].sum().to_dict()

    # Commodity (procurement) cost per resource over the event.
    commodity = {r: qty[r] * costs[r] for r in resources}
    commodity_total = sum(commodity.values())

    def scenario(logistics_pct: float, waste_pct: float) -> dict:
        logistics = commodity_total * logistics_pct
        waste = commodity_total * waste_pct
        total = commodity_total + logistics + waste
        return {"logistics": logistics, "waste": waste, "total": total}

    predictive = scenario(fm["logistics_predictive_pct"], fm["waste_predictive_pct"])
    reactive = scenario(fm["logistics_reactive_pct"], fm["waste_reactive_pct"])

    savings_per_event = reactive["total"] - predictive["total"]
    events = fm["events_per_year"]
    annual_savings = savings_per_event * events
    system_cost = fm["system_cost_inr_per_year"]
    net_annual = annual_savings - system_cost
    roi = (net_annual / system_cost) if system_cost else float("inf")

    return {
        "horizon": horizon,
        "qty": qty,
        "commodity": commodity,
        "commodity_total": commodity_total,
        "predictive": predictive,
        "reactive": reactive,
        "savings_per_event": savings_per_event,
        "events_per_year": events,
        "annual_savings": annual_savings,
        "system_cost": system_cost,
        "net_annual": net_annual,
        "roi": roi,
    }


def render(r: dict) -> str:
    lines: list[str] = []
    L = lines.append
    L(f"# Financial Model Output (horizon = {r['horizon']} days)\n")
    L("## 1. Commodity cost (from model forecast)\n")
    L("| Resource | Forecast quantity | Cost |")
    L("|----------|------------------:|-----:|")
    for res, c in r["commodity"].items():
        L(f"| {res} | {r['qty'][res]:,.0f} | {_inr(c)} |")
    L(f"| **Total commodity** | | **{_inr(r['commodity_total'])}** |\n")

    L("## 2. Scenario comparison (per major event)\n")
    L("| Cost component | Predictive (pre-positioned) | Reactive (emergency) |")
    L("|----------------|----------------------------:|---------------------:|")
    L(f"| Commodity | {_inr(r['commodity_total'])} | {_inr(r['commodity_total'])} |")
    L(f"| Logistics | {_inr(r['predictive']['logistics'])} | {_inr(r['reactive']['logistics'])} |")
    L(f"| Waste / over-procurement | {_inr(r['predictive']['waste'])} | {_inr(r['reactive']['waste'])} |")
    L(f"| **Total per event** | **{_inr(r['predictive']['total'])}** | **{_inr(r['reactive']['total'])}** |\n")
    L(f"**Saving per event: {_inr(r['savings_per_event'])}**\n")

    L("## 3. Annualised return\n")
    L(f"- Major events per year: **{r['events_per_year']}**")
    L(f"- Gross annual saving: **{_inr(r['annual_savings'])}**")
    L(f"- System cost / year: {_inr(r['system_cost'])}")
    L(f"- **Net annual saving: {_inr(r['net_annual'])}**")
    L(f"- **ROI: {r['roi'] * 100:,.0f}%**  (≈ {r['annual_savings'] / r['system_cost']:.0f}x cost recovered)\n")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the relief financial model")
    parser.add_argument("--horizon", type=int, default=7)
    args = parser.parse_args()
    print(render(compute(horizon=args.horizon)))


if __name__ == "__main__":
    main()
