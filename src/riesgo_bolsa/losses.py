"""Portfolio loss and empirical risk measures."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt


def portfolio_losses(
    prices: npt.ArrayLike, demands: npt.ArrayLike, contract_price: float, coverage: float
) -> np.ndarray:
    """Compute losses in COP relative to buying all demand at the contract price."""
    p = np.asarray(prices, dtype=float)
    q = np.asarray(demands, dtype=float)
    if p.shape != q.shape or p.ndim != 2:
        raise ValueError("prices and demands must be two-dimensional arrays with equal shape")
    if not 0 <= coverage <= 1:
        raise ValueError("coverage must be in [0, 1]")
    budget = contract_price * q.sum(axis=1)
    cost = (q * (coverage * contract_price + (1 - coverage) * p)).sum(axis=1)
    return cost - budget


def unit_losses(
    prices: npt.ArrayLike, demands: npt.ArrayLike, contract_price: float, coverage: float
) -> np.ndarray:
    """Return the loss of each path divided by its own energy, in COP/kWh.

    Without coverage this is the demand-weighted mean price minus the contract price.
    """
    energy = np.asarray(demands, dtype=float).sum(axis=1)
    return portfolio_losses(prices, demands, contract_price, coverage) / energy


def value_at_risk(losses: npt.ArrayLike, level: float = 0.95) -> float:
    """Return the empirical loss quantile."""
    x = np.asarray(losses, dtype=float)
    return float(np.quantile(x, level, method="higher"))


def expected_shortfall(losses: npt.ArrayLike, level: float = 0.95) -> float:
    """Return the mean of the worst ``(1 - level)`` fraction of the sample.

    When that fraction is not a whole number of scenarios, the last one enters with its
    fractional weight. This is the minimum of the Rockafellar-Uryasev objective.
    """
    x = np.sort(np.asarray(losses, dtype=float))[::-1]
    if x.size == 0 or not 0 < level < 1:
        raise ValueError("losses cannot be empty and level must be in (0, 1)")
    tail = round((1 - level) * x.size, 9)
    whole = int(tail)
    total = x[:whole].sum()
    if tail > whole:
        total += (tail - whole) * x[whole]
    return float(total / tail)


def risk_summary(losses: npt.ArrayLike, level: float = 0.95) -> dict[str, float]:
    """Summarize a loss sample in its own unit."""
    x = np.asarray(losses, dtype=float)
    return {
        "mean": float(x.mean()),
        "p05": float(np.quantile(x, 0.05)),
        "p50": float(np.quantile(x, 0.50)),
        "p95": float(np.quantile(x, 0.95)),
        "var": value_at_risk(x, level),
        "es": expected_shortfall(x, level),
    }
