import duckdb
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Energy & Carbon Scheduler", layout="wide")
st.title("⚡ Dynamic Industrial Energy Cost & Carbon Scheduler")
st.caption("Live European grid data (SMARD + Open-Meteo) • DuckDB • LightGBM • PuLP Optimization")

con = duckdb.connect("data/energy.duckdb", read_only=True)
df = con.execute("SELECT * FROM optimized_schedule ORDER BY timestamp_utc").fetchdf()

# Load forecast table if it exists
tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
forecast_df = (
    con.execute("SELECT * FROM forecast_results ORDER BY timestamp_utc").fetchdf()
    if "forecast_results" in tables
    else None
)

# Sidebar controls
st.sidebar.header("Industrial Task Settings")
power_kw = st.sidebar.slider("Task Power (kW)", 100, 2000, 500, step=100)
duration_hours = st.sidebar.slider("Duration (hours)", 1, 8, 4)

power_mw = power_kw / 1000.0
opt_df = df[df["selected"] == 1]
base_df = df.iloc[9 : 9 + duration_hours]

opt_cost = (opt_df["price_eur_mwh"] * power_mw).sum()
base_cost = (base_df["price_eur_mwh"] * power_mw).sum()
opt_co2 = (opt_df["co2_g_kwh"] * power_kw / 1000.0).sum()
base_co2 = (base_df["co2_g_kwh"] * power_kw / 1000.0).sum()

savings_eur = base_cost - opt_cost
savings_pct = (savings_eur / base_cost * 100) if base_cost > 0 else 0
co2_saved = base_co2 - opt_co2

# Headline KPI cards
col1, col2, col3, col4 = st.columns(4)
col1.metric("Baseline Cost (Fixed)", f"€{base_cost:.2f}")
col2.metric("Optimized Cost (PuLP)", f"€{opt_cost:.2f}", f"-€{savings_eur:.2f}")
col3.metric("Estimated Savings", f"{savings_pct:.1f}%")
col4.metric("CO₂ Avoided", f"{co2_saved:.1f} kg")

# Optimization chart
fig = go.Figure()
fig.add_trace(go.Scatter(
    x=df["timestamp_utc"], y=df["price_eur_mwh"],
    mode="lines+markers", name="Electricity Price (€/MWh)",
    line=dict(color="#1f77b4", width=2)
))
fig.add_trace(go.Bar(
    x=opt_df["timestamp_utc"], y=opt_df["price_eur_mwh"],
    name="Optimal Run Window (PuLP)", marker_color="rgba(44, 160, 44, 0.5)"
))
fig.update_layout(
    title="Electricity Price & Recommended Optimal Run Windows",
    xaxis_title="Timestamp (UTC)", yaxis_title="Price (€/MWh)",
    hovermode="x unified", height=400
)
st.plotly_chart(fig, width="stretch")

# LightGBM forecast comparison chart
if forecast_df is not None and not forecast_df.empty:
    st.subheader("LightGBM Price Forecast vs. Actuals (Test Set)")
    f_fig = go.Figure()
    f_fig.add_trace(go.Scatter(
        x=forecast_df["timestamp_utc"], y=forecast_df["price_eur_mwh"],
        mode="lines+markers", name="Actual Price (€/MWh)", line=dict(color="#1f77b4")
    ))
    f_fig.add_trace(go.Scatter(
        x=forecast_df["timestamp_utc"], y=forecast_df["pred_lgbm"],
        mode="lines", name="LightGBM Forecast (€/MWh)", line=dict(color="#ff7f0e", dash="dash")
    ))
    f_fig.add_trace(go.Scatter(
        x=forecast_df["timestamp_utc"], y=forecast_df["pred_naive"],
        mode="lines", name="Naive Baseline (Lag-24)", line=dict(color="#7f7f7f", dash="dot")
    ))
    f_fig.update_layout(
        xaxis_title="Timestamp (UTC)", yaxis_title="Price (€/MWh)",
        hovermode="x unified", height=360
    )
    st.plotly_chart(f_fig, width="stretch")

st.subheader("Live Grid Data & Schedule Table")
st.dataframe(
    df[["timestamp_utc", "f_410", "renewable_share", "price_eur_mwh", "co2_g_kwh", "selected"]].tail(28),
    width="stretch"
)
