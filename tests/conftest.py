"""Shared fixtures: the test suite never touches the network."""

import socket

import numpy as np
import pandas as pd
import pytest


@pytest.fixture(autouse=True)
def _no_network(monkeypatch) -> None:
    def refuse(*args, **kwargs):
        raise RuntimeError("Tests must not use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def make_root(tmp_path):
    """Build a synthetic project root with hourly prices and daily series."""

    def build(name: str = "base", start: str = "2019-01-01", days: int = 900, seed: int = 1):
        root = tmp_path / name
        processed = root / "data/processed"
        processed.mkdir(parents=True)
        rng = np.random.default_rng(seed)
        calendar = pd.date_range(start, periods=days, freq="D")
        log_price = np.empty(days)
        log_price[0] = 5.0
        for i in range(1, days):
            log_price[i] = 5.0 + 0.95 * (log_price[i - 1] - 5.0) + rng.normal(0, 0.08)
        hours = pd.date_range(start, periods=days * 24, freq="h")
        weekly = np.where(calendar.dayofweek == 6, 0.85, 1.0)
        tables = {
            "price_hourly": ("timestamp", hours, np.repeat(np.exp(log_price), 24)),
            "demand_hourly": (
                "timestamp",
                hours,
                np.repeat(1e6 * weekly * np.exp(rng.normal(0, 0.02, days)), 24),
            ),
            "hydro_daily": ("date", calendar, rng.uniform(1, 2, days)),
            "reservoir_daily": ("date", calendar, rng.uniform(1, 2, days)),
            "contract_price_daily": ("date", calendar, np.linspace(140, 160, days)),
        }
        for table, (column, index, values) in tables.items():
            pd.DataFrame({column: index, "value": values}).to_parquet(
                processed / f"{table}.parquet", index=False
            )
        return root

    return build
