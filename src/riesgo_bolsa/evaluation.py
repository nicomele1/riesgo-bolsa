"""Forecast comparison and risk backtests with their uncertainty."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt
from scipy.stats import chi2


def block_bootstrap_interval(
    values: npt.ArrayLike, block: int, seed: int, level: float = 0.95, draws: int = 10_000
) -> tuple[float, float]:
    """Percentile interval of the mean by circular block bootstrap (Politis and Romano)."""
    x = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, x.size, size=(draws, int(np.ceil(x.size / block))))
    index = (starts[..., None] + np.arange(block)).reshape(draws, -1)[:, : x.size] % x.size
    tail = (1 - level) / 2
    low, high = np.quantile(x[index].mean(axis=1), [tail, 1 - tail])
    return float(low), float(high)


def _term(count: np.ndarray, probability: np.ndarray) -> np.ndarray:
    """Return ``count * log(probability)`` with ``0 * log(0) = 0``."""
    safe = np.where(count > 0, probability, 1.0)
    return count * np.log(safe)


def kupiec_statistic(exceptions: npt.ArrayLike, size: int, probability: float) -> np.ndarray:
    """Likelihood ratio of unconditional coverage (Kupiec, 1995), chi-square with 1 df."""
    x = np.asarray(exceptions, dtype=float)
    rate = x / size
    null = _term(x, np.full_like(x, probability)) + _term(
        size - x, np.full_like(x, 1 - probability)
    )
    return -2 * (null - _term(x, rate) - _term(size - x, 1 - rate))


def independence_statistic(hits: npt.ArrayLike) -> np.ndarray:
    """Likelihood ratio of independence (Christoffersen, 1998), chi-square with 1 df.

    ``hits`` has time on its last axis, so many simulated histories fit in one call.
    """
    h = np.asarray(hits, dtype=bool)
    before, after = h[..., :-1], h[..., 1:]
    n00 = (~before & ~after).sum(axis=-1).astype(float)
    n01 = (~before & after).sum(axis=-1).astype(float)
    n10 = (before & ~after).sum(axis=-1).astype(float)
    n11 = (before & after).sum(axis=-1).astype(float)
    pi0 = n01 / np.maximum(n00 + n01, 1)
    pi1 = n11 / np.maximum(n10 + n11, 1)
    pi = (n01 + n11) / (n00 + n01 + n10 + n11)
    null = _term(n00 + n10, 1 - pi) + _term(n01 + n11, pi)
    free = _term(n00, 1 - pi0) + _term(n01, pi0) + _term(n10, 1 - pi1) + _term(n11, pi1)
    return np.maximum(-2 * (null - free), 0.0)


def var_tests(hits: npt.ArrayLike, probability: float) -> dict[str, float]:
    """Run the coverage, independence and joint tests on one sequence of exceptions."""
    h = np.asarray(hits, dtype=bool)
    coverage = float(kupiec_statistic(h.sum(), h.size, probability))
    independence = float(independence_statistic(h))
    return {
        "origins": h.size,
        "exceptions": int(h.sum()),
        "expected_exceptions": h.size * probability,
        "kupiec_p": float(chi2.sf(coverage, 1)),
        "independence_p": float(chi2.sf(independence, 1)),
        "conditional_p": float(chi2.sf(coverage + independence, 2)),
    }


def markov_hits(
    rate: float, persistence: float, size: int, draws: int, rng: np.random.Generator
) -> np.ndarray:
    """Simulate exceptions with long-run ``rate`` and ``P(hit | hit) = persistence``."""
    after_calm = rate * (1 - persistence) / (1 - rate)
    uniforms = rng.random((draws, size))
    hits = np.empty((draws, size), dtype=bool)
    hits[:, 0] = uniforms[:, 0] < rate
    for t in range(1, size):
        hits[:, t] = uniforms[:, t] < np.where(hits[:, t - 1], persistence, after_calm)
    return hits


def power_table(
    size: int, probability: float, seed: int, draws: int = 10_000
) -> list[dict[str, float | str]]:
    """Estimate how often each 5 % test rejects under several true behaviours."""
    rng = np.random.default_rng(seed)
    one, two = chi2.ppf(0.95, 1), chi2.ppf(0.95, 2)
    cases = [(rate, rate) for rate in (0.05, 0.075, 0.10, 0.15, 0.20)]
    cases += [(0.05, 0.30), (0.05, 0.50), (0.10, 0.50)]
    rows = []
    for rate, persistence in cases:
        hits = markov_hits(rate, persistence, size, draws, rng)
        coverage = kupiec_statistic(hits.sum(axis=1), size, probability)
        independence = independence_statistic(hits)
        rows.append(
            {
                "true_rate": rate,
                "rate_after_exception": persistence,
                "kupiec_rejects": float((coverage > one).mean()),
                "independence_rejects": float((independence > one).mean()),
                "conditional_rejects": float((coverage + independence > two).mean()),
            }
        )
    return rows


def es_statistic(
    values: npt.ArrayLike, var: npt.ArrayLike, es: npt.ArrayLike, alpha: float
) -> np.ndarray:
    """Second statistic of Acerbi and Szekely (2014), for positive costs.

    Its expected value is zero when VaR and ES are right and negative when the tail is
    worse than forecast. Time is on the first axis.
    """
    x = np.asarray(values, dtype=float)
    shape = (-1,) + (1,) * (x.ndim - 1)
    v = np.asarray(var, dtype=float).reshape(shape)
    e = np.asarray(es, dtype=float).reshape(shape)
    if np.any(e <= 0):
        raise ValueError("The statistic needs a positive ES")
    return 1 - (x * (x > v) / e).sum(axis=0) / (x.shape[0] * (1 - alpha))


def es_test(
    observed: npt.ArrayLike,
    simulated: npt.ArrayLike,
    var: npt.ArrayLike,
    es: npt.ArrayLike,
    alpha: float,
) -> dict[str, float]:
    """One-sided ES test; the null distribution comes from the forecasts themselves.

    ``simulated`` has one row of independent predictive draws per origin.
    """
    statistic = float(es_statistic(observed, var, es, alpha))
    null = es_statistic(simulated, var, es, alpha)
    return {
        "es_z2": statistic,
        "es_p": float((1 + (null <= statistic).sum()) / (1 + null.size)),
        "es_z2_critical_5pct": float(np.quantile(null, 0.05)),
    }
