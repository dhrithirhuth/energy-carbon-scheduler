# Project Build Log

## Milestone 1: Setup & Live API Verification
- **Date:** 2026-12-29
- **Action:** Verified live SMARD API endpoints (`410` Grid Load, `4067` Wind Onshore, `4068` Solar).
- **Environment:** Created project structure in VS Code and prepared documentation.
- **Next Step:** Activate `.venv`, push to GitHub, and run `src/ingest.py`.

## Milestone 2: Ingestion, Optimization & Dashboard
- **Date:** 2026-12-29
- **Ingestion (`src/ingest.py`):** Pulled 336 hourly records from SMARD API (`410`, `4067`, `4068`) and Open-Meteo into `data/energy.duckdb`.
- **Optimization (`src/optimize.py`):** Pinned `pulp<4` and solved 4h @ 500 kW scheduling problem.
  - Baseline Cost (Fixed): €334.17 | Optimized Cost (PuLP): €320.34
  - Savings: **€13.83 (4.1%)**
- **Dashboard (`app/dashboard.py`):** Built interactive Streamlit + Plotly web app with KPI cards and task sliders.
- **Automation:** Added `.github/workflows/ingest_and_optimize.yml` (runs every 6 hours UTC).

## Milestone 3: Predictive Forecasting (ML)
- **Date:** 2026-12-29
- **Model (`src/train_forecast.py`):** Trained LightGBM regressor on chronological 80/20 split using hour, day-of-week, temperature, wind speed, and lag features (`lag_1`, `lag_24`).
- **Validation:** Compared MAE/RMSE against naive lag-24 baseline and saved predictions to `forecast_results` in DuckDB.
