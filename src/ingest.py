import duckdb
import pandas as pd
import requests

SMARD_BASE = "https://www.smard.de/app/chart_data"

def fetch_smard_latest(filter_id: str, region: str = "DE") -> pd.DataFrame:
    """Pulls the most recent hourly chunk from the SMARD API."""
    idx_url = f"{SMARD_BASE}/{filter_id}/{region}/index_hour.json"
    timestamps = requests.get(idx_url, timeout=15).json()["timestamps"]
    latest_ts = timestamps[-1]

    data_url = f"{SMARD_BASE}/{filter_id}/{region}/{filter_id}_{region}_hour_{latest_ts}.json"
    series = requests.get(data_url, timeout=15).json()["series"]

    df = pd.DataFrame(series, columns=["ts_ms", f"f_{filter_id}"])
    df["timestamp_utc"] = pd.to_datetime(df["ts_ms"], unit="ms", utc=True)
    return df.drop(columns=["ts_ms"])

def fetch_open_meteo(lat: float = 51.16, lon: float = 10.45) -> pd.DataFrame:
    """Pulls hourly wind speed (100m) and temperature for Germany's centroid."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,wind_speed_100m",
        "past_days": 7,
        "forecast_days": 3,
        "timezone": "UTC",
    }
    hourly = requests.get(url, params=params, timeout=15).json()["hourly"]
    df = pd.DataFrame(hourly)
    df["timestamp_utc"] = pd.to_datetime(df["time"], utc=True)
    return df.drop(columns=["time"])

def main():
    # Fetch SMARD grid load (410), onshore wind (4067), solar (4068)
    load = fetch_smard_latest("410")
    wind = fetch_smard_latest("4067")
    solar = fetch_smard_latest("4068")
    weather = fetch_open_meteo()

    df = (
        load.merge(wind, on="timestamp_utc", how="outer")
        .merge(solar, on="timestamp_utc", how="outer")
        .merge(weather, on="timestamp_utc", how="outer")
        .sort_values("timestamp_utc")
    )

    con = duckdb.connect("data/energy.duckdb")
    con.execute("CREATE OR REPLACE TABLE raw_energy_weather AS SELECT * FROM df")
    print(f"Loaded {len(df)} hourly records into DuckDB.")

if __name__ == "__main__":
    main()
