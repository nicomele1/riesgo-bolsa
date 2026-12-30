"""Loss distribution, its uncertainty and the coverage decision at the report origin."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from riesgo_bolsa.backtest import SEED, origin_rng
from riesgo_bolsa.config import PROJECT_ROOT, Assumptions, load_assumptions
from riesgo_bolsa.hedge import (
    closed_form_coverage,
    lambda_threshold,
    optimize_coverage,
    penalized_coverage,
)
from riesgo_bolsa.information import InformationSet, information_set
from riesgo_bolsa.losses import portfolio_losses, risk_summary, unit_losses
from riesgo_bolsa.models.baselines import (
    JointHistory,
    joint_history,
    m1_joint_paths,
    simulate_joint,
)
from riesgo_bolsa.models.target import Target

MONTE_CARLO_RUNS = 100
HISTORY_RUNS = 300
HISTORY_BLOCK = 30


def resample_history(history: JointHistory, rng: np.random.Generator) -> JointHistory:
    """Resample the daily shocks in 30-day blocks, keeping price and demand together."""
    size = history.price_changes.size
    starts = rng.integers(0, size, size=int(np.ceil(size / HISTORY_BLOCK)))
    index = (starts[:, None] + np.arange(HISTORY_BLOCK)).ravel()[:size] % size
    return replace(
        history,
        price_changes=history.price_changes[index],
        demand_shocks=history.demand_shocks[index],
    )


def _summaries(
    prices: np.ndarray, demands: np.ndarray, k: float, coverage: float, a: Assumptions
) -> dict[str, float]:
    unit = risk_summary(unit_losses(prices, demands, k, coverage), a.alpha)
    cop = risk_summary(
        a.demand_fraction * portfolio_losses(prices, demands, k, coverage), a.alpha
    )
    return {f"{n}_cop_kwh": v for n, v in unit.items()} | {f"{n}_cop": v for n, v in cop.items()}


def uncertainty(info: InformationSet, a: Assumptions) -> pd.DataFrame:
    """Separate Monte Carlo error from the uncertainty of a finite history."""
    history, k = joint_history(info), info.contract_price
    target = Target(info.origin_date)
    skipped = target.skipped_steps(info)
    runs: dict[str, list[dict[str, float]]] = {"monte_carlo": [], "history": []}
    for source, count in (("monte_carlo", MONTE_CARLO_RUNS), ("history", HISTORY_RUNS)):
        for run in range(count):
            rng = np.random.default_rng([SEED, len(source), run])
            used = history if source == "monte_carlo" else resample_history(history, rng)
            prices, demands = simulate_joint(used, target, skipped, rng)
            runs[source].append(_summaries(prices, demands, k, 0.0, a))
    rows = []
    for source, values in runs.items():
        frame = pd.DataFrame(values)
        for measure in frame.columns:
            x = frame[measure]
            rows.append(
                {"source": source, "measure": measure, "runs": len(x), "std": x.std(ddof=1),
                 "low_95": x.quantile(0.025), "high_95": x.quantile(0.975)}
            )
    return pd.DataFrame(rows)


def sensitivity(weighted_price: np.ndarray, k: float, a: Assumptions) -> pd.DataFrame:
    """Solve the coverage problem over a grid of contract prices and ES limits."""
    rows = []
    for multiplier in a.contract_multipliers:
        losses = weighted_price - multiplier * k
        summary = risk_summary(losses, a.alpha)
        for limit in a.es_limits:
            rows.append(
                {"contract_multiplier": multiplier, "contract_price": multiplier * k,
                 "es_limit": limit, "mean_loss": summary["mean"], "es": summary["es"],
                 "coverage_cvxpy": optimize_coverage(losses, a.alpha, limit),
                 "coverage_formula": closed_form_coverage(losses, a.alpha, limit)}
            )
    return pd.DataFrame(rows)


def threshold_table(weighted_price: np.ndarray, k: float, a: Assumptions) -> pd.DataFrame:
    """Show that the penalized objective only gives corner solutions."""
    rows = []
    for multiplier in a.contract_multipliers:
        losses = weighted_price - multiplier * k
        threshold = lambda_threshold(losses, a.alpha)
        summary = risk_summary(losses, a.alpha)
        interior = 0 < threshold < np.inf
        rows.append(
            {"contract_multiplier": multiplier, "contract_price": multiplier * k,
             "mean_loss": summary["mean"], "es": summary["es"], "lambda_threshold": threshold,
             "coverage_below": penalized_coverage(losses, a.alpha, 0.9 * threshold)
             if interior else np.nan,
             "coverage_above": penalized_coverage(losses, a.alpha, 1.1 * threshold)
             if interior else np.nan}
        )
    return pd.DataFrame(rows)


def main() -> None:
    a = load_assumptions()
    output = PROJECT_ROOT / "reports/tables"
    output.mkdir(parents=True, exist_ok=True)
    info = information_set(a.report_origin, PROJECT_ROOT)
    k = info.contract_price
    prices, demands = m1_joint_paths(info, origin_rng(a.report_origin, "M1"))
    unit = unit_losses(prices, demands, k, 0.0)
    best = optimize_coverage(unit, a.alpha, a.es_limit)
    exact = closed_form_coverage(unit, a.alpha, a.es_limit)
    context = {
        "origin": a.report_origin.date(),
        "last_price_day": info.daily["day"].iloc[-1].date(),
        "last_price": info.daily["price"].iloc[-1],
        "contract_price": k,
        "es_limit": a.es_limit,
        "demand_fraction": a.demand_fraction,
        "mean_energy_kwh": a.demand_fraction * demands.sum(axis=1).mean(),
        "probability_of_loss": float((unit > 0).mean()),
        "coverage_cvxpy": best,
        "coverage_formula": exact,
    }
    tables = {
        "risk_context": pd.DataFrame([context]),
        "risk_summary": pd.DataFrame(
            [{"coverage": c, **_summaries(prices, demands, k, c, a)} for c in (0.0, exact)]
        ),
        "risk_uncertainty": uncertainty(info, a),
        "hedge_sensitivity": sensitivity(unit + k, k, a),
        "hedge_lambda_threshold": threshold_table(unit + k, k, a),
        "risk_distribution": pd.DataFrame(
            {"quantile": np.linspace(0.005, 0.995, 199),
             "loss_cop_kwh": np.quantile(unit, np.linspace(0.005, 0.995, 199))}
        ),
    }
    for name, table in tables.items():
        table.to_csv(output / f"{name}.csv", index=False)
        if name != "risk_distribution":
            print(f"\n{name}\n{table.round(4).to_string(index=False)}")


if __name__ == "__main__":
    main()
