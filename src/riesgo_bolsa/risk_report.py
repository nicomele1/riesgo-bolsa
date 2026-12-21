"""Generate pre-final loss and hedge tables."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.hedge import grid_check, optimize_coverage
from riesgo_bolsa.losses import portfolio_losses, risk_summary
from riesgo_bolsa.simulate import daily_joint_history, simulate_joint_blocks


def generate(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate risk summary and cost-risk frontier before the reserved period."""
    price = pd.read_parquet(root / "data/processed/price_hourly.parquet")
    latest = price["timestamp"].max()
    cutoff = (latest.to_period("M") - 24).to_timestamp()
    daily = daily_joint_history(root, cutoff)
    contracts = pd.read_parquet(root / "data/processed/contract_price_daily.parquet")
    contract_price = float(contracts.loc[contracts["date"] < cutoff, "value"].iloc[-1])
    prices, demands = simulate_joint_blocks(daily, np.random.default_rng(2027))
    total_demand = float(demands.sum(axis=1).mean())
    summaries = []
    for coverage in (0.0, 1.0):
        losses = portfolio_losses(prices, demands, contract_price, coverage)
        summaries.append({"coverage": coverage, **risk_summary(losses, total_demand)})
    risk = pd.DataFrame(summaries)
    frontier = []
    for risk_aversion in (0.0, 0.25, 0.5, 1.0, 2.0, 5.0):
        result = optimize_coverage(prices, demands, contract_price, risk_aversion=risk_aversion)
        grid_coverage, grid_objective = grid_check(
            prices, demands, contract_price, 0.95, risk_aversion
        )
        frontier.append(
            {
                "risk_aversion": risk_aversion,
                **result,
                "grid_coverage": grid_coverage,
                "grid_objective": grid_objective,
            }
        )
    return risk, pd.DataFrame(frontier)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    output = root / "reports/tables"
    output.mkdir(parents=True, exist_ok=True)
    risk, frontier = generate(root)
    risk.to_csv(output / "risk_summary_pre_final.csv", index=False)
    frontier.to_csv(output / "hedge_frontier_pre_final.csv", index=False)
    print(risk.to_string(index=False))
    print(frontier.to_string(index=False))


if __name__ == "__main__":
    main()
