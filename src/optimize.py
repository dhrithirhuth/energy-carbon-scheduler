import duckdb
import pandas as pd
import pulp

def optimize_task(duration_hours: int = 4, power_kw: float = 500.0):
    con = duckdb.connect("data/energy.duckdb")
    df = con.execute("SELECT * FROM raw_energy_weather ORDER BY timestamp_utc").fetchdf()

    # Keep only rows that have actual SMARD grid load data
    df = df.dropna(subset=["f_410"]).ffill().bfill()

    # Compute renewable share & proxy metrics from live SMARD load/wind/solar
    df["renewable_mwh"] = df["f_4067"].fillna(0) + df["f_4068"].fillna(0)
    df["renewable_share"] = (df["renewable_mwh"] / df["f_410"].replace(0, 1)).clip(0, 1)

    # Proxy day-ahead price (€/MWh) & carbon intensity (g CO2/kWh)
    df["price_eur_mwh"] = (140 - 95 * df["renewable_share"] + 0.0005 * df["f_410"]).clip(15, 250)
    df["co2_g_kwh"] = (480 - 380 * df["renewable_share"]).clip(40, 500)

    # Take the latest 48 hours of actual grid data
    sched_df = df.tail(48).reset_index(drop=True)
    n = len(sched_df)
    power_mw = power_kw / 1000.0

    # --- PuLP Optimization Model ---
    prob = pulp.LpProblem("Industrial_Energy_Scheduler", pulp.LpMinimize)
    x = [pulp.LpVariable(f"run_h{i}", cat="Binary") for i in range(n)]

    # Objective: Minimize total electricity cost (€)
    prob += pulp.lpSum([x[i] * power_mw * sched_df.loc[i, "price_eur_mwh"] for i in range(n)])

    # Constraint: Task must run for exactly `duration_hours`
    prob += pulp.lpSum(x) == duration_hours

    prob.solve(pulp.PULP_CBC_CMD(msg=False))

    sched_df["selected"] = [int(pulp.value(var)) for var in x]

    # Compare Optimized vs. Naive Baseline (fixed daytime window)
    opt_cost = (sched_df["selected"] * power_mw * sched_df["price_eur_mwh"]).sum()
    opt_co2 = (sched_df["selected"] * power_kw * sched_df["co2_g_kwh"] / 1000.0).sum()

    baseline = sched_df.iloc[9 : 9 + duration_hours]
    base_cost = (power_mw * baseline["price_eur_mwh"]).sum()
    base_co2 = (power_kw * baseline["co2_g_kwh"] / 1000.0).sum()

    print(f"=== Task: {duration_hours}h @ {power_kw:.0f} kW (Latest {n}h window) ===")
    print(f"Baseline Cost (Fixed): €{base_cost:.2f} | CO2: {base_co2:.1f} kg")
    print(f"Optimized Cost (PuLP): €{opt_cost:.2f} | CO2: {opt_co2:.1f} kg")
    print(f"SAVINGS:               €{base_cost - opt_cost:.2f} ({(1 - opt_cost/base_cost)*100:.1f}%) | CO2 Saved: {base_co2 - opt_co2:.1f} kg")

    # Save enriched schedule table back to DuckDB for the dashboard
    con.execute("CREATE OR REPLACE TABLE optimized_schedule AS SELECT * FROM sched_df")
    print("\nSaved results to DuckDB table 'optimized_schedule'.")

if __name__ == "__main__":
    optimize_task()
