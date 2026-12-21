import pandas as pd

from riesgo_bolsa.explore import daily_weighted_price


def test_daily_weighted_price_uses_energy_weights() -> None:
    timestamps = pd.to_datetime(["2024-01-01 00:00", "2024-01-01 01:00"])
    price = pd.DataFrame({"timestamp": timestamps, "value": [10, 20]})
    demand = pd.DataFrame({"timestamp": timestamps, "value": [1, 3]})
    result = daily_weighted_price(price, demand)
    assert result.loc[0, "price"] == 17.5
