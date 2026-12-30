"""Contract coverage that minimizes expected loss under an ES limit."""

from __future__ import annotations

import cvxpy as cp
import numpy as np
import numpy.typing as npt

from riesgo_bolsa.losses import expected_shortfall


def coverage_constraints(
    coverage: cp.Variable,
    eta: cp.Variable,
    excess: cp.Variable,
    uncovered: np.ndarray,
    alpha: float,
    es_limit: float,
) -> list[cp.Constraint]:
    """Return the constraints of the coverage program.

    ``uncovered`` holds the scenario losses without coverage, ``L_s(0)``, and
    ``L_s(c) = (1 - c) L_s(0)``. The constraints must state that:

    1. coverage is a fraction between 0 and 1;
    2. ``excess_s`` is at least zero and at least ``L_s(c) - eta``;
    3. ``eta + sum(excess) / ((1 - alpha) S)``, an upper bound of the ES, is at most
       ``es_limit``.
    """
    losses = (1 - coverage) * uncovered
    return [
        coverage >= 0,
        coverage <= 1,
        excess >= 0,
        excess >= losses - eta,
        eta + cp.sum(excess) / ((1 - alpha) * uncovered.size) <= es_limit,
    ]


def optimize_coverage(uncovered: npt.ArrayLike, alpha: float, es_limit: float) -> float:
    """Solve ``min E[L(c)]`` subject to ``ES(L(c)) <= es_limit`` with CVXPY."""
    losses = np.asarray(uncovered, dtype=float)
    if es_limit < 0:
        raise ValueError("es_limit cannot be negative: full coverage has zero loss")
    coverage, eta = cp.Variable(), cp.Variable()
    excess = cp.Variable(losses.size)
    constraints = coverage_constraints(coverage, eta, excess, losses, alpha, es_limit)
    problem = cp.Problem(cp.Minimize((1 - coverage) * losses.mean()), constraints)
    problem.solve(solver="CLARABEL")
    if problem.status != cp.OPTIMAL:
        raise RuntimeError(f"Coverage optimization failed: {problem.status}")
    return float(np.clip(coverage.value, 0.0, 1.0))


def closed_form_coverage(uncovered: npt.ArrayLike, alpha: float, es_limit: float) -> float:
    """Return the exact solution of the coverage program.

    With a non-negative mean, full coverage is optimal: it has the lowest mean and no risk.
    With a negative mean, the solution is the smallest coverage that meets the limit.
    """
    losses = np.asarray(uncovered, dtype=float)
    if es_limit < 0:
        raise ValueError("es_limit cannot be negative: full coverage has zero loss")
    if losses.mean() >= 0:
        return 1.0
    shortfall = expected_shortfall(losses, alpha)
    return 0.0 if shortfall <= es_limit else 1.0 - es_limit / shortfall


def lambda_threshold(uncovered: npt.ArrayLike, alpha: float) -> float:
    """Return the risk aversion where ``mean + lambda * ES`` jumps from c=0 to c=1.

    It is zero when the mean is not negative and infinite when there is no tail loss.
    """
    losses = np.asarray(uncovered, dtype=float)
    mean, shortfall = losses.mean(), expected_shortfall(losses, alpha)
    if mean >= 0:
        return 0.0
    return float(-mean / shortfall) if shortfall > 0 else float("inf")


def penalized_coverage(uncovered: npt.ArrayLike, alpha: float, risk_aversion: float) -> float:
    """Minimize ``mean + lambda * ES`` over a coverage grid, to show the corner solutions."""
    losses = np.asarray(uncovered, dtype=float)
    grid = np.linspace(0.0, 1.0, 21)
    values = [
        ((1 - c) * losses).mean() + risk_aversion * expected_shortfall((1 - c) * losses, alpha)
        for c in grid
    ]
    return float(grid[int(np.argmin(values))])
