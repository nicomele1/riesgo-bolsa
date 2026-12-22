"""One-shot evaluation on the reserved final period."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.backtest import realized_daily, target_mean
from riesgo_bolsa.models.advanced import m2_mean_reversion, m3_regimes
from riesgo_bolsa.models.baselines import m0_climatology, m1_block_bootstrap
from riesgo_bolsa.scoring import crps_sample, pinball_sample


def final_origins(daily: pd.DataFrame, months: int = 24) -> list[pd.Timestamp]:
    """Return the reserved monthly origins exactly once."""
    latest_day = daily["day"].max()
    latest_month = latest_day.to_period("M").to_timestamp()
    latest_month_rows = daily[daily["day"] >= latest_month]
    if latest_month_rows["day"].nunique() < latest_day.days_in_month:
        latest_complete_month = latest_month - pd.DateOffset(months=1)
    else:
        latest_complete_month = latest_month
    first = latest_complete_month - pd.DateOffset(months=months - 1)
    last = latest_complete_month
    return list(pd.date_range(first, last, freq="MS"))


def run_once(root: Path, seed: int = 2027) -> pd.DataFrame:
    """Run the locked final evaluation for M0 through M3."""
    daily = realized_daily(root)
    rng = np.random.default_rng(seed)
    simulators = {
        "M0": m0_climatology,
        "M1": m1_block_bootstrap,
        "M2": m2_mean_reversion,
        "M3": m3_regimes,
    }
    rows: list[dict[str, object]] = []
    for origin in final_origins(daily):
        observed = target_mean(daily, origin)
        if observed is None:
            continue
        for model, simulator in simulators.items():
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
    output = root / "reports/tables/final_reserved_24m.csv"
    marker = root / "reports/tables/final_reserved_24m.done"
    if marker.exists() or output.exists():
        raise RuntimeError("The reserved final evaluation has already been executed")
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = run_once(root)
    frame.to_csv(output, index=False)
    marker.write_text("Executed once; do not rerun or overwrite.\n")
    print(frame.groupby("model")["crps"].agg(["count", "mean"]).to_string())


if __name__ == "__main__":
    main()
