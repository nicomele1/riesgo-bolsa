"""Forward backtest of the price models and of the M1 loss distribution."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.config import PROJECT_ROOT, Assumptions, load_assumptions
from riesgo_bolsa.evaluation import block_bootstrap_interval, es_test, power_table, var_tests
from riesgo_bolsa.hedge import closed_form_coverage
from riesgo_bolsa.information import InformationSet, information_set
from riesgo_bolsa.losses import expected_shortfall, portfolio_losses, unit_losses, value_at_risk
from riesgo_bolsa.market import realized_daily
from riesgo_bolsa.models import SIMULATORS
from riesgo_bolsa.models.baselines import m1_joint_paths
from riesgo_bolsa.periods import HORIZON, backtest_origins
from riesgo_bolsa.scoring import crps_sample, pinball_sample

SEED = 2027
THRESHOLD = 500.0
MAIN_BLOCK = 6
BLOCKS = (3, MAIN_BLOCK, 12)


@dataclass(frozen=True)
class BacktestResult:
    """Per-origin scores, per-origin risk forecasts and predictive cost draws of M1."""

    scores: pd.DataFrame
    risk: pd.DataFrame
    cost_draws: np.ndarray


def origin_rng(origin: pd.Timestamp, model: str) -> np.random.Generator:
    """Return a generator that depends only on the seed, the origin and the model."""
    return np.random.default_rng([SEED, int(f"{origin:%Y%m%d}"), int(model[1:])])


def target_window(daily: pd.DataFrame, origin: pd.Timestamp, days: int = HORIZON) -> pd.DataFrame:
    """Return the realized days of a target window, which must be complete."""
    end = origin + pd.Timedelta(days=days)
    window = daily[(daily["day"] >= origin) & (daily["day"] < end)]
    if len(window) != days:
        raise ValueError(f"Incomplete target window at {origin.date()}")
    return window


def score_row(samples: np.ndarray, observed: float) -> dict[str, float]:
    """Score one predictive sample."""
    low, high = np.quantile(samples, [0.05, 0.95])
    probability = float(np.mean(samples > THRESHOLD))
    return {
        "observed_mean_price": observed,
        "crps": crps_sample(samples, observed),
        **{f"pinball_{q:.2f}": pinball_sample(samples, observed, q) for q in (0.5, 0.9, 0.95)},
        "p05": float(low),
        "p50": float(np.median(samples)),
        "p95": float(high),
        "inside_90": float(low <= observed <= high),
        "pit": float(np.mean(samples <= observed)),
        "probability_above_500": probability,
        "observation_above_500": float(observed > THRESHOLD),
        "brier": (probability - float(observed > THRESHOLD)) ** 2,
    }


def risk_row(
    info: InformationSet, window: pd.DataFrame, assumptions: Assumptions
) -> tuple[dict[str, float], np.ndarray]:
    """Forecast the uncovered loss with M1 and compare it with the realized one."""
    k, alpha = info.contract_price, assumptions.alpha
    prices, demands = m1_joint_paths(info, origin_rng(info.origin_date, "M1"))
    unit = unit_losses(prices, demands, k, 0.0)
    cop = assumptions.demand_fraction * portfolio_losses(prices, demands, k, 0.0)
    real_p = window["price"].to_numpy()[None, :]
    real_q = window["demand"].to_numpy()[None, :]
    realized = float(unit_losses(real_p, real_q, k, 0.0)[0])
    coverage = closed_form_coverage(unit, alpha, assumptions.es_limit)
    row = {
        "contract_price": k,
        "mean_loss": float(unit.mean()),
        "var": value_at_risk(unit, alpha),
        "es": expected_shortfall(unit, alpha),
        "realized_loss": realized,
        "mean_loss_cop": float(cop.mean()),
        "var_cop": value_at_risk(cop, alpha),
        "es_cop": expected_shortfall(cop, alpha),
        "realized_loss_cop": assumptions.demand_fraction
        * float(portfolio_losses(real_p, real_q, k, 0.0)[0]),
        "coverage": coverage,
        "realized_loss_covered": (1 - coverage) * realized,
    }
    row["exception"] = float(realized > row["var"])
    return row, unit + k


def run_origins(
    root: Path, origins: list[pd.Timestamp], assumptions: Assumptions
) -> BacktestResult:
    """Score M0 to M3 and the M1 loss distribution at every origin."""
    daily = realized_daily(root)
    scores, risk, draws = [], [], []
    for origin in origins:
        window = target_window(daily, origin)
        observed = float(window["price"].mean())
        info = information_set(origin, root)
        for model, simulator in SIMULATORS.items():
            samples = simulator(info, origin_rng(origin, model))
            scores.append(
                {"origin": origin.date(), "model": model, **score_row(samples, observed)}
            )
        row, cost = risk_row(info, window, assumptions)
        risk.append({"origin": origin.date(), **row})
        draws.append(cost)
    return BacktestResult(pd.DataFrame(scores), pd.DataFrame(risk), np.array(draws))


def model_summary(scores: pd.DataFrame) -> pd.DataFrame:
    """Average the scores and give the CRPS difference against M1 with its interval."""
    columns = ["crps", "pinball_0.50", "pinball_0.90", "pinball_0.95", "inside_90", "brier"]
    summary = scores.groupby("model")[columns].mean()
    summary.insert(0, "origins", scores.groupby("model").size())
    crps = scores.pivot(index="origin", columns="model", values="crps")
    for model in summary.index:
        difference = (crps[model] - crps["M1"]).to_numpy()
        summary.loc[model, "crps_minus_m1"] = difference.mean()
        for block in BLOCKS:
            low, high = block_bootstrap_interval(difference, block, SEED)
            suffix = "" if block == MAIN_BLOCK else f"_block{block}"
            summary.loc[model, [f"ci_low{suffix}", f"ci_high{suffix}"]] = low, high
    return summary.reset_index()


def pit_histogram(scores: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """Count PIT values per bin and model."""
    edges = np.linspace(0, 1, bins + 1)
    rows = []
    for model, group in scores.groupby("model"):
        counts, _ = np.histogram(group["pit"], edges)
        for low, high, count in zip(edges[:-1], edges[1:], counts, strict=True):
            rows.append(
                {"model": model, "low": round(low, 2), "high": round(high, 2),
                 "count": int(count), "expected": len(group) / bins}
            )
    return pd.DataFrame(rows)


def reliability(scores: pd.DataFrame, bins: int = 5) -> pd.DataFrame:
    """Compare forecast and observed frequency of exceeding the price threshold."""
    group = pd.cut(scores["probability_above_500"], np.linspace(0, 1, bins + 1),
                   include_lowest=True, labels=False)
    table = scores.assign(bin=group).groupby(["model", "bin"], as_index=False).agg(
        origins=("brier", "size"),
        mean_probability=("probability_above_500", "mean"),
        observed_frequency=("observation_above_500", "mean"),
    )
    return table


def risk_tests(result: BacktestResult, alpha: float) -> pd.DataFrame:
    """Backtest VaR and ES of the uncovered loss."""
    risk = result.risk
    k = risk["contract_price"]
    tests = var_tests(risk["exception"], 1 - alpha)
    # The ES statistic needs positive values, so it runs on the purchase cost, loss + K.
    tests |= es_test(
        risk["realized_loss"] + k, result.cost_draws, risk["var"] + k, risk["es"] + k, alpha
    )
    return pd.DataFrame([tests])


def hedge_history(result: BacktestResult, a: Assumptions) -> pd.DataFrame:
    """Count the coverage decisions over all origins for several contract prices and limits."""
    rows = []
    contract = result.risk["contract_price"].to_numpy()
    for multiplier in a.contract_multipliers:
        losses = result.cost_draws - multiplier * contract[:, None]
        for limit in a.es_limits:
            c = np.array([closed_form_coverage(x, a.alpha, limit) for x in losses])
            rows.append(
                {"contract_multiplier": multiplier, "es_limit": limit, "origins": c.size,
                 "no_coverage": int((c == 0).sum()), "partial": int(((c > 0) & (c < 1)).sum()),
                 "full_coverage": int((c == 1).sum()), "mean_coverage": float(c.mean())}
            )
    return pd.DataFrame(rows)


def write_tables(result: BacktestResult, output: Path, prefix: str, alpha: float) -> None:
    """Write every backtest table under a common prefix."""
    output.mkdir(parents=True, exist_ok=True)
    tables = {
        "scores": result.scores,
        "risk": result.risk,
        "model_summary": model_summary(result.scores),
        "pit": pit_histogram(result.scores),
        "reliability": reliability(result.scores),
        "risk_tests": risk_tests(result, alpha),
    }
    for name, table in tables.items():
        table.to_csv(output / f"{prefix}_{name}.csv", index=False)
        if name in ("model_summary", "risk_tests"):
            print(f"\n{prefix}_{name}\n{table.round(3).to_string(index=False)}")


def main() -> None:
    assumptions = load_assumptions()
    output = PROJECT_ROOT / "reports/tables"
    origins = backtest_origins(assumptions)
    result = run_origins(PROJECT_ROOT, origins, assumptions)
    write_tables(result, output, "backtest", assumptions.alpha)
    hedge = hedge_history(result, assumptions)
    hedge.to_csv(output / "backtest_hedge.csv", index=False)
    print(f"\nbacktest_hedge\n{hedge.round(3).to_string(index=False)}")
    power = pd.DataFrame(power_table(len(origins), 1 - assumptions.alpha, SEED))
    power.to_csv(output / "backtest_power.csv", index=False)
    print(f"\nbacktest_power\n{power.round(3).to_string(index=False)}")


if __name__ == "__main__":
    main()
