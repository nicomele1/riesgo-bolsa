"""Point-in-time data access for all forecasting models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class InformationSet:
    """Data observable at one forecast origin."""

    origin_date: pd.Timestamp
    price_hourly: pd.DataFrame
    demand_hourly: pd.DataFrame
    hydro_daily: pd.DataFrame
    reservoir_daily: pd.DataFrame
    contract_price_daily: pd.DataFrame


def information_set(origin_date: date | str | pd.Timestamp, root: Path) -> InformationSet:
    """Return only records conservatively available at ``origin_date``."""
    origin = pd.Timestamp(origin_date).normalize()
    price = pd.read_parquet(root / "data/processed/price_hourly.parquet")
    demand = pd.read_parquet(root / "data/processed/demand_hourly.parquet")
    hydro = pd.read_parquet(root / "data/processed/hydro_daily.parquet")
    reservoir = pd.read_parquet(root / "data/processed/reservoir_daily.parquet")
    contracts = pd.read_parquet(root / "data/processed/contract_price_daily.parquet")
    price_cutoff = origin - timedelta(days=3)
    daily_cutoff = origin - timedelta(days=1)
    return InformationSet(
        origin_date=origin,
        price_hourly=price[price["timestamp"] < price_cutoff].copy(),
        demand_hourly=demand[demand["timestamp"] < daily_cutoff].copy(),
        hydro_daily=hydro[hydro["date"] < daily_cutoff].copy(),
        reservoir_daily=reservoir[reservoir["date"] < daily_cutoff].copy(),
        contract_price_daily=contracts[contracts["date"] < daily_cutoff].copy(),
    )


def daily_price_from_information(info: InformationSet) -> pd.DataFrame:
    """Build demand-weighted daily price from the point-in-time information set."""
    merged = info.price_hourly.merge(info.demand_hourly, on="timestamp", suffixes=("_price", "_demand"))
    merged["day"] = merged["timestamp"].dt.floor("D")
    merged["weighted"] = merged["value_price"] * merged["value_demand"]
    result = merged.groupby("day", as_index=False).agg(
        weighted=("weighted", "sum"), demand=("value_demand", "sum"), hours=("timestamp", "size")
    )
    result["price"] = result["weighted"] / result["demand"]
    result = result[result["hours"] == 24].copy()
    return result.sort_values("day").reset_index(drop=True)
