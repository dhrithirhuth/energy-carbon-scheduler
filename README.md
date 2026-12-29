# Dynamic Industrial Energy Cost & Carbon Scheduler

An end-to-end European Data Science pipeline that pulls live grid load, renewable generation, and weather forecasts to schedule flexible industrial tasks into the cheapest and lowest-carbon time windows.

## Tech Stack
- **Data Sources:** SMARD API (Bundesnetzagentur), Open-Meteo API
- **Storage & ETL:** DuckDB, Python (`requests`, `pandas`)
- **Forecasting:** LightGBM, scikit-learn
- **Optimization:** PuLP (Linear Programming)
- **Dashboard:** Streamlit, Plotly
- **Automation:** GitHub Actions
