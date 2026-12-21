import numpy as np

from riesgo_bolsa.hedge import optimize_coverage
from riesgo_bolsa.losses import expected_shortfall, portfolio_losses, value_at_risk


def test_losses_risk_and_coverage_boundaries() -> None:
    prices = np.array([[1.0, 3.0], [2.0, 4.0], [5.0, 7.0]])
    demand = np.ones_like(prices)
    assert np.allclose(portfolio_losses(prices, demand, 2.0, 0.0), [0.0, 2.0, 8.0])
    assert np.all(portfolio_losses(prices, demand, 2.0, 1.0) == 0)
    assert value_at_risk([1.0, 2.0, 10.0, 20.0], 0.75) == 20.0
    assert expected_shortfall([1.0, 2.0, 10.0, 20.0], 0.75) == 20.0


def test_coverage_optimizer_respects_bounds() -> None:
    prices = np.array([[1.0, 3.0], [2.0, 4.0], [5.0, 7.0]])
    demand = np.ones_like(prices)
    result = optimize_coverage(prices, demand, 2.0, alpha=0.95, risk_aversion=1.0)
    assert 0.0 <= result["coverage"] <= 1.0
