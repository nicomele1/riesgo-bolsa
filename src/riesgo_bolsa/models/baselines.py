"""M0 and M1 baseline predictive distributions."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from riesgo_bolsa.information import InformationSet
from riesgo_bolsa.models.target import Target, resolve_target

N_PATHS = 10_000
BLOCK_SIZE = 7
LEVEL_WINDOW = 28


def m0_climatology(
    info: InformationSet, rng: np.random.Generator, target: Target | None = None
) -> np.ndarray:
    """Sample historical window means that start in the same calendar month."""
    target = resolve_target(info, target)
    values = info.daily.set_index("day")["price"].asfreq("D")
    means = values.rolling(target.days, min_periods=target.days).mean()
    means = means.shift(-(target.days - 1)).dropna()
    same_month = means[means.index.month == target.start.month]
    candidates = (same_month if len(same_month) else means).to_numpy()
    if candidates.size == 0:
        raise ValueError(f"No complete historical windows at {info.origin_date.date()}")
    return rng.choice(candidates, size=N_PATHS, replace=True)


def block_indices(
    size: int, steps: int, rng: np.random.Generator, n_paths: int = N_PATHS
) -> np.ndarray:
    """Return ``n_paths`` rows of ``steps`` indices made of contiguous blocks."""
    starts = np.arange(0, size - BLOCK_SIZE + 1)
    n_blocks = int(np.ceil(steps / BLOCK_SIZE))
    selected = rng.choice(starts, size=(n_paths, n_blocks), replace=True)
    return (selected[..., None] + np.arange(BLOCK_SIZE)).reshape(n_paths, -1)[:, :steps]


@dataclass(frozen=True)
class JointHistory:
    """Daily shocks of M1. Row ``i`` of both arrays belongs to the same calendar day."""

    last_log_price: float
    price_changes: np.ndarray
    demand_shocks: np.ndarray
    demand_level: float
    weekday_effect: np.ndarray


def joint_history(info: InformationSet) -> JointHistory:
    """Split the known history into daily price changes and demand shocks.

    A demand shock is the log deviation from the previous 28-day level and the weekday
    effect. Days whose demand is not known yet carry a zero shock.
    """
    daily = info.daily
    if len(daily) < 61:
        raise ValueError("M1 needs at least 61 complete historical days")
    log_price = np.log(daily["price"].to_numpy(dtype=float))
    log_demand = np.log(daily["demand"])
    level = log_demand.shift(1).rolling(LEVEL_WINDOW, min_periods=1).mean()
    weekday = daily["day"].dt.dayofweek
    deviation = log_demand - level
    effect = deviation.groupby(weekday).mean().reindex(range(7)).fillna(0.0).to_numpy()
    shocks = (deviation - effect[weekday.to_numpy()]).fillna(0.0).to_numpy()
    return JointHistory(
        last_log_price=float(log_price[-1]),
        price_changes=np.diff(log_price),
        demand_shocks=shocks[1:],
        demand_level=float(log_demand.dropna().tail(LEVEL_WINDOW).mean()),
        weekday_effect=effect,
    )


def simulate_joint(
    history: JointHistory,
    target: Target,
    skipped: int,
    rng: np.random.Generator,
    n_paths: int = N_PATHS,
) -> tuple[np.ndarray, np.ndarray]:
    """Simulate joint daily price and demand paths over the target window."""
    steps = skipped + target.days
    index = block_indices(history.price_changes.size, steps, rng, n_paths)
    log_paths = history.last_log_price + np.cumsum(history.price_changes[index], axis=1)
    calendar = pd.date_range(target.start, periods=target.days, freq="D")
    base = history.demand_level + history.weekday_effect[calendar.dayofweek]
    log_demand = base + history.demand_shocks[index[:, skipped:]]
    return np.exp(log_paths[:, skipped:]), np.exp(log_demand)


def m1_joint_paths(
    info: InformationSet, rng: np.random.Generator, target: Target | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Simulate M1 price paths together with system demand from one origin."""
    target = resolve_target(info, target)
    return simulate_joint(joint_history(info), target, target.skipped_steps(info), rng)


def m1_block_bootstrap(
    info: InformationSet, rng: np.random.Generator, target: Target | None = None
) -> np.ndarray:
    """Return the target-window mean price of the M1 paths."""
    return m1_joint_paths(info, rng, target)[0].mean(axis=1)
