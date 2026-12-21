from datetime import date

from riesgo_bolsa.information import information_set
from riesgo_bolsa.models.baselines import m1_block_bootstrap


def test_information_set_excludes_data_after_origin(tmp_path) -> None:
    import pandas as pd

    processed = tmp_path / "data/processed"
    processed.mkdir(parents=True)
    for name, column, values in [
        ("price_hourly", "timestamp", ["2024-01-01", "2024-01-05"]),
        ("demand_hourly", "timestamp", ["2024-01-01", "2024-01-05"]),
    ]:
        pd.DataFrame({column: pd.to_datetime(values), "value": [1.0, 2.0]}).to_parquet(
            processed / f"{name}.parquet", index=False
        )
    for name in ["hydro_daily", "reservoir_daily", "contract_price_daily"]:
        pd.DataFrame({"date": pd.to_datetime(["2024-01-01", "2024-01-05"]), "value": [1.0, 2.0]}).to_parquet(
            processed / f"{name}.parquet", index=False
        )
    info = information_set(date(2024, 1, 5), tmp_path)
    assert info.price_hourly["timestamp"].max() == pd.Timestamp("2024-01-01")


def test_future_values_do_not_change_m1_prediction(tmp_path) -> None:
    import numpy as np
    import pandas as pd

    timestamps = pd.date_range("2024-01-01", periods=100 * 24, freq="h")
    values = np.linspace(100.0, 200.0, len(timestamps))
    for root, future_value in [(tmp_path / "base", 200.0), (tmp_path / "altered", 1e12)]:
        processed = root / "data/processed"
        processed.mkdir(parents=True)
        price = pd.DataFrame({"timestamp": timestamps, "value": values})
        demand = pd.DataFrame({"timestamp": timestamps, "value": np.ones(len(timestamps))})
        origin = pd.Timestamp("2024-03-20")
        price.loc[price["timestamp"] >= origin, "value"] = future_value
        for name, frame in [("price_hourly", price), ("demand_hourly", demand)]:
            frame.to_parquet(processed / f"{name}.parquet", index=False)
        daily = pd.DataFrame({"date": timestamps.normalize().unique(), "value": 1.0})
        for name in ["hydro_daily", "reservoir_daily", "contract_price_daily"]:
            daily.to_parquet(processed / f"{name}.parquet", index=False)
    first = m1_block_bootstrap(pd.Timestamp("2024-03-20"), tmp_path / "base", np.random.default_rng(7))
    second = m1_block_bootstrap(pd.Timestamp("2024-03-20"), tmp_path / "altered", np.random.default_rng(7))
    np.testing.assert_array_equal(first, second)
