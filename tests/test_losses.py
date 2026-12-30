import numpy as np
import pytest

from riesgo_bolsa.losses import (
    expected_shortfall,
    portfolio_losses,
    unit_losses,
    value_at_risk,
)

PRICES = np.array([[1.0, 3.0], [2.0, 4.0], [5.0, 7.0]])


def test_losses_and_risk_calculated_by_hand() -> None:
    demand = np.ones_like(PRICES)
    np.testing.assert_allclose(portfolio_losses(PRICES, demand, 2.0, 0.0), [0.0, 2.0, 8.0])
    np.testing.assert_allclose(portfolio_losses(PRICES, demand, 2.0, 1.0), 0.0)
    assert value_at_risk([1.0, 2.0, 10.0, 20.0], 0.75) == 20.0
    assert expected_shortfall([1.0, 2.0, 10.0, 20.0], 0.75) == 20.0


def test_tail_of_ten_thousand_has_five_hundred_scenarios() -> None:
    assert expected_shortfall(np.arange(1, 10_001), 0.95) == np.arange(9_501, 10_001).mean()


def test_fractional_tail_is_the_rockafellar_uryasev_minimum() -> None:
    x = np.array([1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0])
    objective = [eta + np.maximum(x - eta, 0).sum() / (0.2 * x.size) for eta in x]
    assert expected_shortfall(x, 0.8) == pytest.approx(min(objective))


def test_unit_loss_is_weighted_price_minus_contract() -> None:
    demand = np.array([[1.0, 3.0]] * 3)
    weighted = (PRICES * demand).sum(axis=1) / 4
    np.testing.assert_allclose(unit_losses(PRICES, demand, 2.0, 0.0), weighted - 2.0)


def test_loss_is_linear_in_coverage() -> None:
    demand = np.array([[1.0, 3.0]] * 3)
    full = portfolio_losses(PRICES, demand, 2.5, 0.0)
    covered = portfolio_losses(PRICES, demand, 2.5, 0.3)
    np.testing.assert_allclose(covered, 0.7 * full, atol=1e-12)
