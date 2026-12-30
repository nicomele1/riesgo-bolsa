import numpy as np
import pandas as pd
import pytest

from riesgo_bolsa.config import load_assumptions
from riesgo_bolsa.information import information_set
from riesgo_bolsa.market import TIME_COLUMN
from riesgo_bolsa.models import SIMULATORS
from riesgo_bolsa.models.baselines import m1_joint_paths

ORIGIN = pd.Timestamp("2021-03-01")


def corrupt_unknown(root) -> None:
    lags = load_assumptions().lags
    for name, column in TIME_COLUMN.items():
        path = root / "data/processed" / f"{name}.parquet"
        frame = pd.read_parquet(path)
        lag = getattr(lags, name.split("_")[0])
        unknown = frame[column] >= ORIGIN - pd.Timedelta(days=lag - 1)
        assert unknown.any()
        frame.loc[unknown, "value"] = 1e12
        frame.to_parquet(path, index=False)


def test_each_series_stops_at_its_configured_lag(make_root) -> None:
    info = information_set(ORIGIN, make_root())
    lags = load_assumptions().lags
    assert (ORIGIN - info.price_hourly["timestamp"].max().normalize()).days == lags.price
    assert (ORIGIN - info.demand_hourly["timestamp"].max().normalize()).days == lags.demand
    assert (ORIGIN - info.hydro_daily["date"].max()).days == lags.hydro
    assert (ORIGIN - info.reservoir_daily["date"].max()).days == lags.reservoir
    assert (ORIGIN - info.contract_price_daily["date"].max()).days == lags.contract


@pytest.mark.parametrize("model", list(SIMULATORS))
def test_unpublished_values_do_not_change_any_prediction(make_root, model) -> None:
    base, altered = make_root("base"), make_root("altered")
    corrupt_unknown(altered)
    first, second = (
        SIMULATORS[model](information_set(ORIGIN, root), np.random.default_rng(7))
        for root in (base, altered)
    )
    np.testing.assert_array_equal(first, second)


def test_unpublished_values_do_not_change_demand_or_contract_price(make_root) -> None:
    base, altered = make_root("base"), make_root("altered")
    corrupt_unknown(altered)
    infos = [information_set(ORIGIN, root) for root in (base, altered)]
    assert infos[0].contract_price == infos[1].contract_price
    paths = [m1_joint_paths(info, np.random.default_rng(7)) for info in infos]
    np.testing.assert_array_equal(paths[0][1], paths[1][1])
