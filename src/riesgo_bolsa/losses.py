"""Portfolio loss and empirical risk measures."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt


def portfolio_losses(
    prices: npt.ArrayLike, demands: npt.ArrayLike, contract_price: float, coverage: float
) -> np.ndarray:
    """Compute losses relative to buying all demand at the contract price."""
    p = np.asarray(prices, dtype=float)
    q = np.asarray(demands, dtype=float)
    if p.shape != q.shape or p.ndim != 2:
        raise ValueError("prices and demands must be two-dimensional arrays with equal shape")
    if not 0 <= coverage <= 1:
        raise ValueError("coverage must be in [0, 1]")
    budget = contract_price * q.sum(axis=1)
    cost = (q * (coverage * contract_price + (1 - coverage) * p)).sum(axis=1)
    return cost - budget


def value_at_risk(losses: npt.ArrayLike, level: float = 0.95) -> float:
    """Return the empirical loss quantile."""
    x = np.asarray(losses, dtype=float)
    return float(np.quantile(x, level, method="higher"))


def expected_shortfall(losses: npt.ArrayLike, level: float = 0.95) -> float:
    """Return the mean of the worst empirical tail."""
    x = np.sort(np.asarray(losses, dtype=float))
    n_tail = max(1, int(np.ceil((1 - level) * x.size)))
    return float(x[-n_tail:].mean())


def risk_summary(losses: npt.ArrayLike, total_demand: float, level: float = 0.95) -> dict[str, float]:
    """Summarize loss risk in pesos and pesos per kWh."""
    x = np.asarray(losses, dtype=float)
    return {
        "mean_cop": float(x.mean()),
        "var_cop": value_at_risk(x, level),
        "es_cop": expected_shortfall(x, level),
        "mean_cop_per_kwh": float(x.mean() / total_demand),
        "var_cop_per_kwh": value_at_risk(x, level) / total_demand,
        "es_cop_per_kwh": expected_shortfall(x, level) / total_demand,
    }
