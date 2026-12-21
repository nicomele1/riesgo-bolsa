"""Convex CVaR-based contract coverage optimization."""

from __future__ import annotations

import cvxpy as cp
import numpy as np
import numpy.typing as npt

from riesgo_bolsa.losses import expected_shortfall, portfolio_losses, value_at_risk


def optimize_coverage(
    prices: npt.ArrayLike,
    demands: npt.ArrayLike,
    contract_price: float,
    alpha: float = 0.95,
    risk_aversion: float = 1.0,
) -> dict[str, float]:
    """Minimize expected loss plus risk-aversion times empirical CVaR."""
    p = np.asarray(prices, dtype=float)
    q = np.asarray(demands, dtype=float)
    scenarios = p.shape[0]
    coverage = cp.Variable()
    eta = cp.Variable()
    losses = cp.sum(cp.multiply(q, coverage * contract_price + (1 - coverage) * p), axis=1)
    losses -= contract_price * np.sum(q, axis=1)
    excess = cp.Variable(scenarios, nonneg=True)
    objective = cp.Minimize(cp.sum(losses) / scenarios + risk_aversion * (
        eta + cp.sum(excess) / ((1 - alpha) * scenarios)
    ))
    constraints = [coverage >= 0, coverage <= 1, excess >= losses - eta]
    problem = cp.Problem(objective, constraints)
    problem.solve(solver="CLARABEL")
    if coverage.value is None:
        raise RuntimeError(f"Coverage optimization failed: {problem.status}")
    c = float(np.clip(coverage.value, 0.0, 1.0))
    realized = portfolio_losses(p, q, contract_price, c)
    return {
        "coverage": c,
        "objective": float(problem.value),
        "var_cop": value_at_risk(realized, alpha),
        "es_cop": expected_shortfall(realized, alpha),
        "mean_cop": float(realized.mean()),
    }


def grid_check(
    prices: npt.ArrayLike,
    demands: npt.ArrayLike,
    contract_price: float,
    alpha: float,
    risk_aversion: float,
    points: int = 101,
) -> tuple[float, float]:
    """Check the convex solution against an equally spaced coverage grid."""
    best_c, best_value = 0.0, float("inf")
    for coverage in np.linspace(0.0, 1.0, points):
        losses = portfolio_losses(prices, demands, contract_price, coverage)
        value = float(losses.mean() + risk_aversion * expected_shortfall(losses, alpha))
        if value < best_value:
            best_c, best_value = float(coverage), value
    return best_c, best_value
