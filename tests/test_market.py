import numpy as np
import pandas as pd

from riesgo_bolsa.market import daily_market, load_table, realized_daily


def test_daily_price_uses_energy_weights() -> None:
    hours = pd.date_range("2024-01-01", periods=24, freq="h")
    price = pd.DataFrame({"timestamp": hours, "value": [10.0] * 12 + [20.0] * 12})
    demand = pd.DataFrame({"timestamp": hours, "value": [1.0] * 12 + [3.0] * 12})
    result = daily_market(price, demand)
    assert result.loc[0, "price"] == 17.5
    assert result.loc[0, "demand"] == 48.0


def test_unknown_demand_uses_last_week_profile_and_stays_missing() -> None:
    hours = pd.date_range("2024-01-01", periods=8 * 24, freq="h")
    price = pd.DataFrame({"timestamp": hours, "value": np.tile([10.0] * 12 + [20.0] * 12, 8)})
    demand = pd.DataFrame({"timestamp": hours, "value": np.tile([1.0] * 12 + [3.0] * 12, 8)})
    result = daily_market(price, demand.iloc[: 7 * 24])
    assert result["price"].tolist() == [17.5] * 8
    assert np.isnan(result["demand"].iloc[-1])


def test_tables_stop_at_the_cutoff(make_root) -> None:
    root = make_root(start="2026-10-01", days=90)
    assert load_table(root, "price_hourly")["timestamp"].max() == pd.Timestamp("2026-11-30 23:00")
    assert realized_daily(root)["day"].max() == pd.Timestamp("2026-11-30")
