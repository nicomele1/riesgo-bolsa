import cvxpy as cp
import numpy as np
import pytest

from riesgo_bolsa.hedge import (
    closed_form_coverage,
    coverage_constraints,
    lambda_threshold,
    optimize_coverage,
    penalized_coverage,
)
from riesgo_bolsa.losses import expected_shortfall

RNG = np.random.default_rng(4)
NEGATIVE_MEAN = RNG.normal(-20.0, 50.0, 1_000)
POSITIVE_MEAN = NEGATIVE_MEAN + 60.0


def feasible(c: float, eta: float, excess: np.ndarray, limit: float) -> bool:
    """Evaluate the constraints at one point."""
    losses = np.array([-10.0, 0.0, 10.0, 30.0])
    variables = cp.Variable(), cp.Variable(), cp.Variable(4)
    for variable, value in zip(variables, (c, eta, excess), strict=True):
        variable.value = np.asarray(value, dtype=float)
    constraints = coverage_constraints(*variables, losses, 0.75, limit)
    return all(bool(np.all(item.value(1e-9))) for item in constraints)


def test_constraints_accept_and_reject_points_checked_by_hand() -> None:
    # With c = 0.5 the losses are -5, 0, 5, 15; the worst quarter is 15, so ES = 15.
    exact = np.array([0.0, 0.0, 0.0, 10.0])
    assert feasible(0.5, 5.0, exact, 15.0)
    assert not feasible(0.5, 5.0, exact, 14.9), "the ES limit must bind"
    assert not feasible(0.5, 5.0, np.array([0.0, 0.0, 0.0, 9.0]), 15.0), "excess is too small"
    assert not feasible(0.5, 5.0, np.array([-1.0, 0.0, 0.0, 10.0]), 15.0), "excess is negative"
    assert not feasible(1.1, 0.0, np.array([1.0, 0.0, 0.0, 0.0]), 15.0), "coverage above one"
    assert not feasible(-0.1, 33.0, np.zeros(4), 40.0), "coverage below zero"


@pytest.mark.parametrize("limit", [0.0, 10.0, 40.0, 1_000.0])
def test_cvxpy_matches_the_formula(limit) -> None:
    for losses in (NEGATIVE_MEAN, POSITIVE_MEAN):
        expected = closed_form_coverage(losses, 0.95, limit)
        assert optimize_coverage(losses, 0.95, limit) == pytest.approx(expected, abs=1e-4)


def test_negative_mean_uses_all_the_risk_limit() -> None:
    c = closed_form_coverage(NEGATIVE_MEAN, 0.95, 30.0)
    assert 0 < c < 1
    assert c == pytest.approx(1 - 30.0 / expected_shortfall(NEGATIVE_MEAN, 0.95))
    assert expected_shortfall((1 - c) * NEGATIVE_MEAN, 0.95) == pytest.approx(30.0)
    assert closed_form_coverage(NEGATIVE_MEAN, 0.95, 1e6) == 0.0


def test_positive_mean_gives_full_coverage_for_any_limit() -> None:
    assert closed_form_coverage(POSITIVE_MEAN, 0.95, 1e6) == 1.0
    assert lambda_threshold(POSITIVE_MEAN, 0.95) == 0.0


def test_penalized_objective_jumps_between_corners_at_the_threshold() -> None:
    threshold = lambda_threshold(NEGATIVE_MEAN, 0.95)
    assert threshold == pytest.approx(
        -NEGATIVE_MEAN.mean() / expected_shortfall(NEGATIVE_MEAN, 0.95)
    )
    assert penalized_coverage(NEGATIVE_MEAN, 0.95, 0.99 * threshold) == 0.0
    assert penalized_coverage(NEGATIVE_MEAN, 0.95, 1.01 * threshold) == 1.0


def test_negative_limit_is_rejected() -> None:
    with pytest.raises(ValueError, match="negative"):
        optimize_coverage(NEGATIVE_MEAN, 0.95, -1.0)
