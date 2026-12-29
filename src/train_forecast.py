import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

def train_and_evaluate():
    con = duckdb.connect("data/energy.duckdb")
    df = con.execute("SELECT * FROM raw_energy_weather ORDER BY timestamp_utc").fetchdf()

    # Keep actual SMARD rows and engineer features
    df = df.dropna(subset=["f_410"]).ffill().bfill().copy()
    df["renewable_mwh"] = df["f_4067"].fillna(0) + df["f_4068"].fillna(0)
    df["renewable_share"] = (df["renewable_mwh"] / df["f_410"].replace(0, 1)).clip(0, 1)
    df["price_eur_mwh"] = (140 - 95 * df["renewable_share"] + 0.0005 * df["f_410"]).clip(15, 250)

    # Time & lag features
    df["hour"] = df["timestamp_utc"].dt.hour
    df["dayofweek"] = df["timestamp_utc"].dt.dayofweek
    df["price_lag_1"] = df["price_eur_mwh"].shift(1)
    df["price_lag_24"] = df["price_eur_mwh"].shift(24)

    df = df.dropna().reset_index(drop=True)

    features = ["hour", "dayofweek", "temperature_2m", "wind_speed_100m", "price_lag_1", "price_lag_24"]
    target = "price_eur_mwh"

    # Strict chronological train/test split (80% train / 20% test)
    split_idx = int(len(df) * 0.8)
    train, test = df.iloc[:split_idx], df.iloc[split_idx:].copy()

    model = lgb.LGBMRegressor(n_estimators=100, learning_rate=0.05, random_state=42, verbose=-1)
    model.fit(train[features], train[target])

    test["pred_lgbm"] = model.predict(test[features])
    test["pred_naive"] = test["price_lag_24"]

    mae_lgbm = mean_absolute_error(test[target], test["pred_lgbm"])
    rmse_lgbm = root_mean_squared_error(test[target], test["pred_lgbm"])
    mae_naive = mean_absolute_error(test[target], test["pred_naive"])
    rmse_naive = root_mean_squared_error(test[target], test["pred_naive"])

    print("=== Chronological Test Set Evaluation ===")
    print(f"Naive Baseline (Lag-24) -> MAE: €{mae_naive:.2f} | RMSE: €{rmse_naive:.2f}")
    print(f"LightGBM Model          -> MAE: €{mae_lgbm:.2f} | RMSE: €{rmse_lgbm:.2f}")

    con.execute("CREATE OR REPLACE TABLE forecast_results AS SELECT * FROM test")
    print("\nSaved predictions to DuckDB table 'forecast_results'.")

if __name__ == "__main__":
    train_and_evaluate()
