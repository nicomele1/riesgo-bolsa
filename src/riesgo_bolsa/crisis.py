"""Illustrative crisis forecasts for NOAA-defined El Niño episodes."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.backtest import realized_daily, target_mean
from riesgo_bolsa.models.baselines import m1_block_bootstrap

EPISODES = {
    "El Nino 2015-2016": ("2015-01-01", "2016-12-31"),
    "El Nino 2023-2024": ("2023-01-01", "2024-12-31"),
}


def monthly_peak(daily: pd.DataFrame, start: str, end: str) -> pd.Timestamp:
    """Return the first day of the highest-price month in an episode."""
    window = daily[(daily["day"] >= start) & (daily["day"] <= end)].copy()
    window["month"] = window["day"].dt.to_period("M").dt.to_timestamp()
    monthly = window.groupby("month", as_index=False)["price"].mean()
    return pd.Timestamp(monthly.loc[monthly["price"].idxmax(), "month"])


def run(root: Path) -> pd.DataFrame:
    """Generate M1 distributions one, two and three months before each peak."""
    daily = realized_daily(root)
    rows = []
    for episode, (start, end) in EPISODES.items():
        peak = monthly_peak(daily, start, end)
        for lead in (3, 2, 1):
            origin = peak - pd.DateOffset(months=lead)
            observed = target_mean(daily, origin)
            samples = m1_block_bootstrap(origin, root, np.random.default_rng(2027 + lead))
            rows.append(
                {
                    "episode": episode,
                    "peak_month": peak.date().isoformat(),
                    "lead_months": lead,
                    "origin": origin.date().isoformat(),
                    "observed_30d_mean": observed,
                    "p05": np.quantile(samples, 0.05),
                    "p50": np.quantile(samples, 0.50),
                    "p95": np.quantile(samples, 0.95),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    output = root / "reports/tables/crisis_m1.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = run(root)
    frame.to_csv(output, index=False)
    print(frame.to_string(index=False))


if __name__ == "__main__":
    main()
