"""M0 and M1 baseline predictive distributions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.information import daily_price_from_information, information_set

N_PATHS = 10_000
HORIZON = 30


def _complete_windows(daily: pd.DataFrame, horizon: int) -> pd.DataFrame:
    values = daily.set_index("day")["price"].sort_index().asfreq("D")
    rolling = values.rolling(horizon, min_periods=horizon).mean().shift(-(horizon - 1))
    rows = rolling.dropna().rename("mean").reset_index()
    rows["end"] = rows["day"] + pd.Timedelta(days=horizon - 1)
    rows["start"] = rows.pop("day")
    rows["last"] = values.reindex(rows["end"]).to_numpy()
    return rows[["start", "mean", "last"]].reset_index(drop=True)


def m0_climatology(origin: pd.Timestamp, root: Path, rng: np.random.Generator) -> np.ndarray:
    """Sample 30-day historical means from the same calendar month."""
    daily = daily_price_from_information(information_set(origin, root))
    windows = _complete_windows(daily, HORIZON)
    candidates = windows[windows["start"].dt.month == origin.month]["mean"].to_numpy()
    if candidates.size == 0:
        candidates = windows["mean"].to_numpy()
    if candidates.size == 0:
        raise ValueError(f"No complete historical windows available at {origin.date()}")
    return rng.choice(candidates, size=N_PATHS, replace=True)


def m1_block_bootstrap(origin: pd.Timestamp, root: Path, rng: np.random.Generator) -> np.ndarray:
    """Simulate 30-day means by block-bootstrapping log-price changes."""
    daily = daily_price_from_information(information_set(origin, root))
    values = daily["price"].to_numpy(dtype=float)
    if values.size < 61:
        raise ValueError("M1 needs at least 61 complete historical days")
    log_values = np.log(values)
    changes = np.diff(log_values)
    block_size = 7
    starts = np.arange(0, changes.size - block_size + 1)
    n_blocks = int(np.ceil(HORIZON / block_size))
    selected = rng.choice(starts, size=(N_PATHS, n_blocks), replace=True)
    block_offsets = np.arange(block_size)
    sampled = changes[selected[..., None] + block_offsets]
    increments = sampled.reshape(N_PATHS, n_blocks * block_size)[:, :HORIZON]
    paths = np.log(values[-1]) + np.cumsum(increments, axis=1)
    return np.exp(paths).mean(axis=1)
