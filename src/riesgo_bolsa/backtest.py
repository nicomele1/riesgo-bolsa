"""Forward backtest for the two baseline models."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.models.advanced import m2_mean_reversion, m3_regimes
from riesgo_bolsa.models.baselines import HORIZON, m0_climatology, m1_block_bootstrap
from riesgo_bolsa.scoring import crps_sample, pinball_sample


def realized_daily(root: Path) -> pd.DataFrame:
    """Build realized daily price from the complete local data."""
    price = pd.read_parquet(root / "data/processed/price_hourly.parquet")
    demand = pd.read_parquet(root / "data/processed/demand_hourly.parquet")
    merged = price.merge(demand, on="timestamp", suffixes=("_price", "_demand"))
    merged["day"] = merged["timestamp"].dt.floor("D")
    merged["weighted"] = merged["value_price"] * merged["value_demand"]
    result = merged.groupby("day", as_index=False).agg(
        weighted=("weighted", "sum"), demand=("value_demand", "sum"), hours=("timestamp", "size")
    )
    result["price"] = result["weighted"] / result["demand"]
    return result[result["hours"] == 24].sort_values("day").reset_index(drop=True)


def monthly_origins(daily: pd.DataFrame, final_months: int = 24) -> list[pd.Timestamp]:
    """Return first-of-month origins excluding the final reserved period."""
    latest = daily["day"].max()
    cutoff = (latest.to_period("M") - final_months).to_timestamp()
    first = daily["day"].min().to_period("M").to_timestamp() + pd.DateOffset(years=2)
    return list(pd.date_range(first, cutoff, freq="MS"))


def target_mean(daily: pd.DataFrame, origin: pd.Timestamp) -> float | None:
    """Return the realized 30-day mean after an origin, if complete."""
    window = daily[(daily["day"] >= origin) & (daily["day"] < origin + pd.Timedelta(days=HORIZON))]
    if len(window) != HORIZON:
        return None
    return float(window["price"].mean())


def run_backtest(root: Path, seed: int = 2027) -> pd.DataFrame:
    """Run M0 and M1 over all eligible monthly origins."""
    daily = realized_daily(root)
    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []
    for origin in monthly_origins(daily):
        observed = target_mean(daily, origin)
        if observed is None:
            continue
        for model, simulator in [("M0", m0_climatology), ("M1", m1_block_bootstrap)]:
            samples = simulator(origin, root, rng)
            row: dict[str, object] = {
                "origin": origin.date().isoformat(),
                "model": model,
                "observed_mean_price": observed,
                "crps": crps_sample(samples, observed),
            }
            for level in (0.50, 0.90, 0.95):
                row[f"pinball_{level:.2f}"] = pinball_sample(samples, observed, level)
            row["probability_above_500"] = float(np.mean(samples > 500))
            row["observation_above_500"] = float(observed > 500)
            rows.append(row)
    return pd.DataFrame(rows)


def run_advanced_backtest(root: Path, seed: int = 2027) -> pd.DataFrame:
    """Run M2 and M3 over the same forward origins as the baseline backtest."""
    daily = realized_daily(root)
    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []
    for origin in monthly_origins(daily):
        observed = target_mean(daily, origin)
        if observed is None:
            continue
        for model, simulator in [("M2", m2_mean_reversion), ("M3", m3_regimes)]:
            try:
                samples = simulator(origin, root, rng)
            except ValueError:
                continue
            rows.append(
                {
                    "origin": origin.date().isoformat(),
                    "model": model,
                    "observed_mean_price": observed,
                    "crps": crps_sample(samples, observed),
                    "pinball_0.50": pinball_sample(samples, observed, 0.50),
                    "pinball_0.90": pinball_sample(samples, observed, 0.90),
                    "pinball_0.95": pinball_sample(samples, observed, 0.95),
                    "probability_above_500": float(np.mean(samples > 500)),
                    "observation_above_500": float(observed > 500),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    output = root / "reports/tables/backtest_baselines.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = run_backtest(root)
    frame.to_csv(output, index=False)
    advanced = run_advanced_backtest(root)
    advanced.to_csv(root / "reports/tables/backtest_advanced.csv", index=False)
    all_scores = pd.concat([frame, advanced], ignore_index=True)
    print(all_scores.groupby("model")["crps"].agg(["count", "mean"]).to_string())


if __name__ == "__main__":
    main()
