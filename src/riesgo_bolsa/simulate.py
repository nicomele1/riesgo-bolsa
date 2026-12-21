"""Joint price-demand scenario simulation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.models.baselines import HORIZON, N_PATHS


def daily_joint_history(root: Path, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Build complete daily price-demand history before a cutoff."""
    price = pd.read_parquet(root / "data/processed/price_hourly.parquet")
    demand = pd.read_parquet(root / "data/processed/demand_hourly.parquet")
    merged = price.merge(demand, on="timestamp", suffixes=("_price", "_demand"))
    merged = merged[merged["timestamp"] < cutoff].copy()
    merged["day"] = merged["timestamp"].dt.floor("D")
    merged["weighted"] = merged["value_price"] * merged["value_demand"]
    daily = merged.groupby("day", as_index=False).agg(
        weighted=("weighted", "sum"), demand=("value_demand", "sum"), hours=("timestamp", "size")
    )
    daily["price"] = daily["weighted"] / daily["demand"]
    return daily[daily["hours"] == 24].sort_values("day").reset_index(drop=True)


def simulate_joint_blocks(
    daily: pd.DataFrame, rng: np.random.Generator, n_paths: int = N_PATHS
) -> tuple[np.ndarray, np.ndarray]:
    """Bootstrap contiguous 30-day price-demand paths jointly."""
    if len(daily) < HORIZON + 30:
        raise ValueError("Not enough daily observations for joint simulation")
    starts = np.arange(0, len(daily) - HORIZON + 1)
    selected = rng.choice(starts, size=n_paths, replace=True)
    offsets = np.arange(HORIZON)
    prices = daily["price"].to_numpy()[selected[:, None] + offsets]
    demands = daily["demand"].to_numpy()[selected[:, None] + offsets]
    return prices, demands
