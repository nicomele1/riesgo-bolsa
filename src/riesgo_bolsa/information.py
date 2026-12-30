"""Point-in-time data access for all forecasting models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from riesgo_bolsa.config import Lags, load_assumptions
from riesgo_bolsa.market import TIME_COLUMN, daily_market, load_table


@dataclass(frozen=True)
class InformationSet:
    """Data observable at one forecast origin."""

    origin_date: pd.Timestamp
    price_hourly: pd.DataFrame
    demand_hourly: pd.DataFrame
    hydro_daily: pd.DataFrame
    reservoir_daily: pd.DataFrame
    contract_price_daily: pd.DataFrame
    daily: pd.DataFrame

    @property
    def contract_price(self) -> float:
        """Last contract price known at the origin, in COP/kWh."""
        known = self.contract_price_daily.dropna(subset=["value"]).sort_values("date")
        if known.empty:
            raise ValueError(f"No contract price known at {self.origin_date.date()}")
        return float(known["value"].iloc[-1])


def information_set(
    origin_date: date | str | pd.Timestamp, root: Path, lags: Lags | None = None
) -> InformationSet:
    """Return only records conservatively available at ``origin_date``.

    A lag of ``n`` days means that the last known day is ``origin_date - n``.
    """
    origin = pd.Timestamp(origin_date).normalize()
    lags = lags or load_assumptions().lags

    def known(name: str, lag: int) -> pd.DataFrame:
        frame = load_table(root, name)
        return frame[frame[TIME_COLUMN[name]] < origin - pd.Timedelta(days=lag - 1)].copy()

    price = known("price_hourly", lags.price)
    demand = known("demand_hourly", lags.demand)
    return InformationSet(
        origin_date=origin,
        price_hourly=price,
        demand_hourly=demand,
        hydro_daily=known("hydro_daily", lags.hydro),
        reservoir_daily=known("reservoir_daily", lags.reservoir),
        contract_price_daily=known("contract_price_daily", lags.contract),
        daily=daily_market(price, demand),
    )
