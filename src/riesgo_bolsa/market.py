"""Daily market series built from the processed hourly tables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from riesgo_bolsa.config import load_assumptions

TIME_COLUMN = {
    "price_hourly": "timestamp",
    "demand_hourly": "timestamp",
    "hydro_daily": "date",
    "reservoir_daily": "date",
    "contract_price_daily": "date",
}


@lru_cache(maxsize=32)
def _read(path: Path, modified: int) -> pd.DataFrame:
    return pd.read_parquet(path)


def load_table(root: Path, name: str) -> pd.DataFrame:
    """Read a processed table up to the configured cutoff date."""
    path = root / "data/processed" / f"{name}.parquet"
    frame = _read(path, path.stat().st_mtime_ns)
    limit = load_assumptions().cutoff_date + pd.Timedelta(days=1)
    return frame[frame[TIME_COLUMN[name]] < limit]


def daily_market(price: pd.DataFrame, demand: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hours into complete days with demand-weighted price and demand.

    Where demand is not known yet, the price is weighted with the demand of the same hour
    one week before and the daily demand is left missing.
    """
    merged = price[["timestamp", "value"]].rename(columns={"value": "p"}).merge(
        demand[["timestamp", "value"]].rename(columns={"value": "q"}), on="timestamp", how="left"
    )
    last_week = demand[["timestamp", "value"]].rename(columns={"value": "w"})
    last_week = last_week.assign(timestamp=last_week["timestamp"] + pd.Timedelta(days=7))
    merged = merged.merge(last_week, on="timestamp", how="left")
    merged["w"] = merged["q"].fillna(merged["w"])
    merged = merged.dropna(subset=["p", "w"])
    merged["day"] = merged["timestamp"].dt.floor("D")
    merged["pw"] = merged["p"] * merged["w"]
    daily = merged.groupby("day", as_index=False).agg(
        pw=("pw", "sum"),
        w=("w", "sum"),
        demand=("q", "sum"),
        known=("q", "count"),
        hours=("timestamp", "size"),
    )
    daily["price"] = daily["pw"] / daily["w"]
    daily["demand"] = daily["demand"].where(daily["known"] == 24)
    daily = daily[daily["hours"] == 24].sort_values("day").reset_index(drop=True)
    return daily[["day", "price", "demand"]]


def realized_daily(root: Path) -> pd.DataFrame:
    """Return the realized daily series up to the cutoff. Only for scoring, never for models."""
    return daily_market(load_table(root, "price_hourly"), load_table(root, "demand_hourly"))
