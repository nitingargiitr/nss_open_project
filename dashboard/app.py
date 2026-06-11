"""
Streamlit dashboard for NGO disaster resource allocation forecasting.

Run: streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import folium
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_pipeline import build_dataset, fill_data_gaps  # noqa: E402
from src.predict import decision_recommendation, forecast_resources  # noqa: E402
from src.utils import load_config  # noqa: E402

st.set_page_config(
    page_title="Odisha Flood Relief Forecast",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

RESOURCE_LABELS = {
    "medical_kits": "Medical Kits",
    "dry_rations_kg": "Dry Rations (kg)",
    "tarpaulin_sheets": "Tarpaulin Sheets",
    "ors_packets": "ORS Packets",
    "drinking_water_liters": "Drinking Water (L)",
}


@st.cache_data(ttl=3600)
def load_data() -> pd.DataFrame:
    return fill_data_gaps(build_dataset())


@st.cache_data(ttl=3600)
def load_all_metrics() -> dict:
    path = PROJECT_ROOT / "models" / "metrics.json"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def load_metrics(horizon: int) -> dict:
    all_m = load_all_metrics()
    return all_m.get(f"h{horizon}", {})


def build_map(district_forecasts: pd.DataFrame, resource: str) -> folium.Map:
    cfg = load_config()
    subset = district_forecasts[district_forecasts["resource"] == resource]
    center_lat = sum(d["lat"] for d in cfg["districts"]) / len(cfg["districts"])
    center_lon = sum(d["lon"] for d in cfg["districts"]) / len(cfg["districts"])

    m = folium.Map(location=[center_lat, center_lon], zoom_start=8, tiles="CartoDB positron")

    for _, row in subset.iterrows():
        dist_cfg = next(d for d in cfg["districts"] if d["name"] == row["district"])
        intensity = min(1.0, row["forecast"] / max(subset["forecast"].max(), 1))
        color = "#d73027" if intensity > 0.6 else "#fc8d59" if intensity > 0.3 else "#91cf60"

        folium.CircleMarker(
            location=[dist_cfg["lat"], dist_cfg["lon"]],
            radius=8 + intensity * 22,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            popup=folium.Popup(
                f"<b>{row['district']}</b><br>"
                f"Forecast: {row['forecast']:,}<br>"
                f"Range: {row['lower_bound']:,} – {row['upper_bound']:,}<br>"
                f"Uncertainty: ±{row['uncertainty_pct']}%",
                max_width=250,
            ),
            tooltip=f"{row['district']}: {row['forecast']:,}",
        ).add_to(m)

    return m


def main() -> None:
    cfg = load_config()
    districts = [d["name"] for d in cfg["districts"]]
    resources = cfg["resources"]
    horizons = cfg["data"]["forecast_horizons"]

    st.title("Odisha Flood Relief — Resource Allocation Forecast")
    st.caption(
        "Predictive analytics for pre-positioning medical kits, rations, tarpaulin, "
        "ORS, and drinking water across coastal Odisha districts."
    )

    with st.sidebar:
        st.header("Forecast Settings")
        selected_district = st.selectbox("District", ["All Districts"] + districts)
        horizon = st.selectbox("Forecast Horizon", horizons, index=0)
        selected_resource = st.selectbox(
            "Primary Resource",
            resources,
            format_func=lambda r: RESOURCE_LABELS.get(r, r),
        )
        st.divider()
        st.markdown("**Data Sources**")
        st.markdown(
            "- **Rainfall:** Open-Meteo ERA5 reanalysis\n"
            "- **Floods:** IMD India Flood Inventory (IFI-Impacts)\n"
            "- **River discharge:** GloFAS via Open-Meteo\n"
            "- **Norms:** SPHERE Handbook"
        )

    model_exists = (PROJECT_ROOT / "models" / "metrics.json").exists()
    if not model_exists:
        st.warning(
            "Models not trained yet. Run `python -m src.train` from the project root, "
            "then refresh this page."
        )
        st.stop()

    district_filter = None if selected_district == "All Districts" else selected_district
    forecasts = forecast_resources(district=district_filter, horizon=horizon)
    metrics = load_metrics(horizon)
    historical = load_data()

    # --- KPI row ---
    k1, k2, k3, k4 = st.columns(4)
    res_forecasts = forecasts[forecasts["resource"] == selected_resource]
    total_demand = int(res_forecasts["forecast"].sum())
    avg_uncertainty = res_forecasts["uncertainty_pct"].mean()
    meets_target = metrics.get("meets_target", False)
    avg_mape = metrics.get("average_mape", 0)

    k1.metric(f"{RESOURCE_LABELS[selected_resource]} (next {horizon}d)", f"{total_demand:,}")
    k2.metric("Model MAPE (avg)", f"{avg_mape:.1f}%")
    k3.metric("Forecast Uncertainty", f"±{avg_uncertainty:.1f}%")
    k4.metric("Accuracy Target (<20%)", "PASS" if meets_target else "REVIEW")

    tab_overview, tab_map, tab_decisions, tab_history, tab_model = st.tabs(
        ["Overview", "Map", "Decisions", "History", "Model"]
    )

    with tab_overview:
        col_chart, col_table = st.columns([2, 1])

        with col_chart:
            pivot = forecasts.pivot(index="district", columns="resource", values="forecast")
            pivot.columns = [RESOURCE_LABELS.get(c, c) for c in pivot.columns]
            fig = px.bar(
                pivot.reset_index().melt(id_vars="district", var_name="Resource", value_name="Demand"),
                x="district",
                y="Demand",
                color="Resource",
                barmode="group",
                title=f"Forecasted Demand by District ({horizon}-day horizon)",
                labels={"district": "District", "Demand": "Units Needed"},
            )
            fig.update_layout(height=420, legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig, use_container_width=True)

        with col_table:
            st.subheader("District Summary")
            summary = res_forecasts[["district", "forecast", "lower_bound", "upper_bound"]].copy()
            summary.columns = ["District", "Forecast", "Low", "High"]
            st.dataframe(summary, hide_index=True, use_container_width=True)

    with tab_map:
        st.subheader(f"Geospatial Demand — {RESOURCE_LABELS[selected_resource]}")
        district_map = build_map(forecasts, selected_resource)
        st_folium(district_map, width=None, height=480, returned_objects=[])

    with tab_decisions:
        st.subheader("Pre-Positioning Recommendations")
        st.info(
            "These yes/no style recommendations combine forecast levels with uncertainty bands. "
            "When uncertainty is high, the system advises MONITOR rather than a hard dispatch."
        )

        decision_rows = []
        for _, row in forecasts.iterrows():
            rec = decision_recommendation(row)
            decision_rows.append(
                {
                    "District": row["district"],
                    "Resource": RESOURCE_LABELS.get(row["resource"], row["resource"]),
                    "Forecast": f"{row['forecast']:,}",
                    "Action": rec["action"],
                    "Confidence": rec["confidence"],
                    "Rationale": rec["rationale"],
                }
            )

        decisions_df = pd.DataFrame(decision_rows)
        action_filter = st.multiselect(
            "Filter by Action",
            options=sorted(decisions_df["Action"].unique()),
            default=sorted(decisions_df["Action"].unique()),
        )
        filtered = decisions_df[decisions_df["Action"].isin(action_filter)]

        def highlight_action(val: str) -> str:
            colors = {
                "PRE-POSITION": "background-color: #fecaca",
                "STANDBY": "background-color: #fef08a",
                "MONITOR": "background-color: #bfdbfe",
                "NO ACTION": "background-color: #bbf7d0",
            }
            return colors.get(val, "")

        st.dataframe(
            filtered.style.map(highlight_action, subset=["Action"]),
            hide_index=True,
            use_container_width=True,
            height=400,
        )

    with tab_history:
        st.subheader("Historical Trends")
        hist_district = st.selectbox("District (history)", districts, key="hist_dist")
        hist_resource = st.selectbox(
            "Resource (history)",
            resources,
            format_func=lambda r: RESOURCE_LABELS.get(r, r),
            key="hist_res",
        )

        hist = historical[historical["district"] == hist_district].tail(180)
        fig_hist = go.Figure()
        fig_hist.add_trace(
            go.Scatter(
                x=hist["date"],
                y=hist[hist_resource],
                mode="lines",
                name="Historical Demand",
                line=dict(color="#2563eb"),
            )
        )
        fig_hist.add_trace(
            go.Scatter(
                x=hist["date"],
                y=hist["rainfall_mm"],
                mode="lines",
                name="Rainfall (mm)",
                yaxis="y2",
                line=dict(color="#94a3b8", dash="dot"),
            )
        )
        fig_hist.update_layout(
            title=f"{hist_district} — {RESOURCE_LABELS[hist_resource]} vs Rainfall",
            yaxis=dict(title="Demand"),
            yaxis2=dict(title="Rainfall (mm)", overlaying="y", side="right"),
            height=400,
            legend=dict(orientation="h", y=-0.15),
        )
        st.plotly_chart(fig_hist, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            rain_imp = (
                historical.groupby("district")[["rainfall_mm", hist_resource]]
                .corr()
                .iloc[0::2, -1]
                .reset_index()
            )
            rain_imp.columns = ["district", "corr", "correlation"]
            fig_rain = px.bar(
                rain_imp,
                x="district",
                y="correlation",
                title="Rainfall ↔ Demand Correlation by District",
                color="correlation",
                color_continuous_scale="RdYlGn_r",
            )
            st.plotly_chart(fig_rain, use_container_width=True)

        with c2:
            inc_imp = (
                historical.groupby("district")[["flood_incidents", hist_resource]]
                .corr()
                .iloc[0::2, -1]
                .reset_index()
            )
            inc_imp.columns = ["district", "corr", "correlation"]
            fig_inc = px.bar(
                inc_imp,
                x="district",
                y="correlation",
                title="Flood Incidents ↔ Demand Correlation",
                color="correlation",
                color_continuous_scale="RdYlGn_r",
            )
            st.plotly_chart(fig_inc, use_container_width=True)

    with tab_model:
        st.subheader("Model Accuracy Report")
        if metrics:
            res_metrics = metrics.get("resources", {})
            metrics_table = pd.DataFrame(res_metrics).T[
                ["mae", "rmse", "mape", "n_train", "n_test"]
            ]
            metrics_table.columns = ["MAE", "RMSE", "MAPE (%)", "Train Rows", "Test Rows"]
            metrics_table.index = [RESOURCE_LABELS.get(i, i) for i in metrics_table.index]
            st.dataframe(metrics_table.round(2), use_container_width=True)

            imp_path = PROJECT_ROOT / "models" / "feature_importance.csv"
            if imp_path.exists():
                imp = pd.read_csv(imp_path)
                top = (
                    imp.groupby("feature")["importance"]
                    .mean()
                    .sort_values(ascending=False)
                    .head(12)
                    .reset_index()
                )
                fig_imp = px.bar(
                    top,
                    x="importance",
                    y="feature",
                    orientation="h",
                    title="Top Features (avg. importance across resources)",
                )
                fig_imp.update_layout(height=400, yaxis=dict(autorange="reversed"))
                st.plotly_chart(fig_imp, use_container_width=True)
        else:
            st.write("No metrics available.")


if __name__ == "__main__":
    main()
