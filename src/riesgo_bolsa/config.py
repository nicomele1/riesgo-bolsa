"""Typed access to the documented assumptions."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSUMPTIONS_PATH = PROJECT_ROOT / "config" / "assumptions.yaml"


@dataclass(frozen=True)
class Lags:
    """Days between a forecast origin and the last observation assumed known."""

    price: int
    demand: int
    hydro: int
    reservoir: int
    contract: int


@dataclass(frozen=True)
class Assumptions:
    """Values read from ``config/assumptions.yaml``."""

    start_date: pd.Timestamp
    cutoff_date: pd.Timestamp
    final_months: int
    request_pause_seconds: float
    lags: Lags
    demand_fraction: float
    alpha: float
    report_origin: pd.Timestamp
    es_limit: float
    contract_multipliers: tuple[float, ...]
    es_limits: tuple[float, ...]


@lru_cache(maxsize=4)
def load_assumptions(path: Path = ASSUMPTIONS_PATH) -> Assumptions:
    """Read and validate the assumptions file."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

    def value(section: str, key: str) -> object:
        return raw[section][key]["value"]

    result = Assumptions(
        start_date=pd.Timestamp(value("data", "start_date")),
        cutoff_date=pd.Timestamp(value("data", "cutoff_date")),
        final_months=int(value("data", "final_months")),
        request_pause_seconds=float(value("data", "request_pause_seconds")),
        lags=Lags(
            **{
                name: int(value("lags", f"{name}_days"))
                for name in ("price", "demand", "hydro", "reservoir", "contract")
            }
        ),
        demand_fraction=float(value("portfolio", "demand_fraction")),
        alpha=float(value("risk", "alpha")),
        report_origin=pd.Timestamp(value("risk", "report_origin")),
        es_limit=float(value("hedge", "es_limit")),
        contract_multipliers=tuple(value("hedge", "sensitivity_contract_multipliers")),
        es_limits=tuple(value("hedge", "sensitivity_es_limits")),
    )
    if not result.cutoff_date.is_month_end:
        raise ValueError("cutoff_date must be the last day of a month")
    if not 0 < result.demand_fraction <= 1 or not 0 < result.alpha < 1 or result.es_limit < 0:
        raise ValueError("demand_fraction, alpha or es_limit is out of range")
    return result
