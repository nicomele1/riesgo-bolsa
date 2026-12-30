"""Parsimonious M2 jump mean reversion and M3 regime models."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from riesgo_bolsa.information import InformationSet
from riesgo_bolsa.models.baselines import N_PATHS
from riesgo_bolsa.models.target import Target, resolve_target
from riesgo_bolsa.periods import HORIZON


@dataclass(frozen=True)
class M2Params:
    """Estimated parameters for the discrete mean-reverting jump process."""

    kappa: float
    theta: float
    sigma: float
    jump_probability: float
    jump_mean: float
    jump_std: float


@dataclass(frozen=True)
class M3Params:
    """Estimated two-state Markov regime parameters."""

    threshold: float
    transition: np.ndarray
    means: np.ndarray
    sigma: float
    counts: np.ndarray
    hydro_state: int | None = None


def estimate_m2(log_prices: np.ndarray) -> M2Params:
    """Estimate M2 by OLS plus a robust residual jump filter."""
    x = np.asarray(log_prices, dtype=float)
    if x.size < 30:
        raise ValueError("M2 needs at least 30 observations")
    design = np.column_stack([np.ones(x.size - 1), x[:-1]])
    intercept, phi = np.linalg.lstsq(design, x[1:], rcond=None)[0]
    kappa = float(np.clip(1.0 - phi, 1e-6, 1.999999))
    theta = float(intercept / kappa)
    residuals = x[1:] - (intercept + phi * x[:-1])
    median = np.median(residuals)
    mad = np.median(np.abs(residuals - median))
    scale = max(1.4826 * mad, 1e-8)
    jump_mask = np.abs(residuals - median) > 3.5 * scale
    ordinary = residuals[~jump_mask]
    jumps = residuals[jump_mask]
    return M2Params(
        kappa=kappa,
        theta=theta,
        sigma=float(np.std(ordinary, ddof=1)) if len(ordinary) > 1 else scale,
        jump_probability=float(jump_mask.mean()),
        jump_mean=float(jumps.mean()) if len(jumps) else 0.0,
        jump_std=float(np.std(jumps, ddof=1)) if len(jumps) > 1 else scale,
    )


def simulate_m2(
    history: np.ndarray,
    params: M2Params,
    rng: np.random.Generator,
    skipped: int = 0,
    days: int = HORIZON,
) -> np.ndarray:
    """Simulate M2 paths and average the ``days`` that follow the first ``skipped`` ones."""
    x0 = float(np.asarray(history)[-1])
    paths = np.empty((N_PATHS, skipped + days), dtype=float)
    current = np.full(N_PATHS, x0)
    for step in range(skipped + days):
        jumps = rng.random(N_PATHS) < params.jump_probability
        shock = rng.normal(0.0, params.sigma, N_PATHS)
        shock[jumps] += rng.normal(params.jump_mean, params.jump_std, jumps.sum())
        current = current + params.kappa * (params.theta - current) + shock
        paths[:, step] = current
    return np.exp(paths[:, skipped:]).mean(axis=1)


def estimate_m3(log_prices: np.ndarray, hydro: np.ndarray | None = None) -> M3Params:
    """Estimate a two-state Markov model using a fixed high-price threshold."""
    x = np.asarray(log_prices, dtype=float)
    if x.size < 60:
        raise ValueError("M3 needs at least 60 observations")
    threshold = float(np.quantile(x, 0.75))
    states = (x > threshold).astype(int)
    counts = np.bincount(states, minlength=2)
    if np.any(counts < 10):
        raise ValueError("M3 regimes are not identifiable: one state has too few observations")
    transition = _transition_matrix(states)
    hydro_state = None
    if hydro is not None and len(hydro) == len(states):
        hydro_state = int(hydro[-1] > np.median(hydro))
        candidate = _transition_by_hydro(states, np.asarray(hydro, dtype=float), hydro_state)
        if candidate is not None:
            transition = candidate
    means = np.array([x[states == state].mean() for state in (0, 1)])
    residuals = x[1:] - means[states[1:]]
    return M3Params(
        threshold=threshold,
        transition=transition,
        means=means,
        sigma=float(np.std(residuals, ddof=1)),
        counts=counts,
        hydro_state=hydro_state,
    )


def _transition_matrix(states: np.ndarray) -> np.ndarray:
    transition = np.zeros((2, 2), dtype=float)
    for first, second in pairwise(states):
        transition[first, second] += 1
    return transition / transition.sum(axis=1, keepdims=True)


def _transition_by_hydro(states: np.ndarray, hydro: np.ndarray, selected: int) -> np.ndarray | None:
    hydro_states = (hydro > np.median(hydro)).astype(int)
    mask = hydro_states[:-1] == selected
    if mask.sum() < 20:
        return None
    transitions = np.zeros((2, 2), dtype=float)
    for first, second in zip(states[:-1][mask], states[1:][mask], strict=True):
        transitions[first, second] += 1
    if np.any(transitions.sum(axis=1) < 5):
        return None
    return transitions / transitions.sum(axis=1, keepdims=True)


def simulate_m3(
    history: np.ndarray,
    params: M3Params,
    rng: np.random.Generator,
    skipped: int = 0,
    days: int = HORIZON,
) -> np.ndarray:
    """Simulate M3 with a frozen transition matrix and average the target days."""
    initial = int(np.asarray(history)[-1] > params.threshold)
    states = np.full(N_PATHS, initial, dtype=int)
    paths = np.empty((N_PATHS, skipped + days), dtype=float)
    for step in range(skipped + days):
        uniforms = rng.random(N_PATHS)
        probabilities = params.transition[states, 1]
        states = (uniforms < probabilities).astype(int)
        paths[:, step] = rng.normal(params.means[states], params.sigma)
    return np.exp(paths[:, skipped:]).mean(axis=1)


def m2_mean_reversion(
    info: InformationSet, rng: np.random.Generator, target: Target | None = None
) -> np.ndarray:
    """Fit and simulate M2 at one point-in-time origin."""
    target = resolve_target(info, target)
    history = np.log(info.daily["price"].to_numpy(dtype=float))
    return simulate_m2(
        history, estimate_m2(history), rng, target.skipped_steps(info), target.days
    )


def m3_regimes(
    info: InformationSet, rng: np.random.Generator, target: Target | None = None
) -> np.ndarray:
    """Fit and simulate M3 at one point-in-time origin."""
    target = resolve_target(info, target)
    hydro = info.hydro_daily.rename(columns={"date": "day", "value": "hydro"})
    joined = info.daily.merge(hydro[["day", "hydro"]], on="day", how="inner")
    history = np.log(joined["price"].to_numpy(dtype=float))
    params = estimate_m3(history, joined["hydro"].to_numpy())
    return simulate_m3(history, params, rng, target.skipped_steps(info), target.days)
