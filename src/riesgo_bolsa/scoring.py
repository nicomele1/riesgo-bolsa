"""Proper scores for empirical predictive distributions."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt


def crps_sample(samples: npt.ArrayLike, observation: float) -> float:
    """Compute the empirical CRPS using the sorted-sample identity."""
    x = np.sort(np.asarray(samples, dtype=float))
    if x.size == 0:
        raise ValueError("samples cannot be empty")
    first = np.mean(np.abs(x - observation))
    weights = (2 * np.arange(1, x.size + 1) - x.size - 1) / x.size**2
    second = np.sum(weights * x)
    return float(first - second)


def pinball_sample(samples: npt.ArrayLike, observation: float, level: float) -> float:
    """Compute pinball loss using the empirical quantile at ``level``."""
    if not 0 < level < 1:
        raise ValueError("level must be in (0, 1)")
    quantile = float(np.quantile(np.asarray(samples, dtype=float), level))
    error = observation - quantile
    return float(max(level * error, (level - 1) * error))
