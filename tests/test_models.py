from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from riesgo_bolsa.information import information_set
from riesgo_bolsa.models import SIMULATORS
from riesgo_bolsa.models.advanced import M2Params, M3Params, simulate_m2, simulate_m3
from riesgo_bolsa.models.baselines import joint_history, m1_block_bootstrap, m1_joint_paths
from riesgo_bolsa.models.target import Target

ORIGIN = pd.Timestamp("2021-03-01")


def trending_info(growth: float = 0.01, days: int = 100) -> SimpleNamespace:
    """Price grows by a constant rate, so every M1 path is known exactly."""
    calendar = pd.date_range(end=ORIGIN - pd.Timedelta(days=4), periods=days, freq="D")
    price = 100 * np.exp(growth * np.arange(days))
    daily = pd.DataFrame({"day": calendar, "price": price, "demand": 1.0})
    return SimpleNamespace(origin_date=ORIGIN, daily=daily)


def test_m1_averages_the_thirty_days_that_start_at_the_origin() -> None:
    info = trending_info()
    last = info.daily["price"].iloc[-1]
    expected = np.mean(last * np.exp(0.01 * np.arange(4, 34)))
    samples = m1_block_bootstrap(info, np.random.default_rng(1))
    np.testing.assert_allclose(samples, expected)


def test_m2_and_m3_skip_the_lag_days() -> None:
    m2 = M2Params(0.5, 5.0, 0.0, 0.0, 0.0, 0.0)
    path = 5.0 + 0.5 ** np.arange(1, 34)
    result = simulate_m2(np.array([6.0]), m2, np.random.default_rng(1), skipped=3, days=30)
    np.testing.assert_allclose(result, np.exp(path[3:]).mean())
    swap = np.array([[0.0, 1.0], [1.0, 0.0]])
    m3 = M3Params(5.5, swap, np.array([5.0, 6.0]), 0.0, np.array([50, 50]))
    result = simulate_m3(np.array([5.0]), m3, np.random.default_rng(1), skipped=1, days=1)
    np.testing.assert_allclose(result, np.exp(5.0))


def test_longer_targets_and_past_targets() -> None:
    info = trending_info()
    assert Target(ORIGIN).skipped_steps(info) == 3
    assert Target(ORIGIN + pd.DateOffset(months=1)).skipped_steps(info) == 34
    with pytest.raises(ValueError, match="before"):
        Target(ORIGIN - pd.Timedelta(days=10)).skipped_steps(info)


def test_joint_paths_match_m1_and_keep_same_day_dependence(make_root) -> None:
    info = information_set(ORIGIN, make_root())
    prices, demands = m1_joint_paths(info, np.random.default_rng(3))
    assert prices.shape == demands.shape == (10_000, 30)
    np.testing.assert_array_equal(
        prices.mean(axis=1), m1_block_bootstrap(info, np.random.default_rng(3))
    )
    known = info.daily["demand"].dropna().tail(28).mean()
    assert abs(demands.mean() / known - 1) < 0.03
    sundays = pd.date_range(ORIGIN, periods=30).dayofweek == 6
    assert demands[:, sundays].mean() < 0.92 * demands[:, ~sundays].mean()


def test_demand_shocks_come_from_the_same_days_as_price_changes() -> None:
    info = trending_info(days=80)
    rng = np.random.default_rng(5)
    shock = rng.normal(0, 0.05, 80)
    info.daily["price"] = np.exp(np.cumsum(shock))
    info.daily["demand"] = np.exp(shock)
    history = joint_history(info)
    assert np.corrcoef(history.price_changes, history.demand_shocks)[0, 1] > 0.8


@pytest.mark.parametrize("model", list(SIMULATORS))
def test_same_seed_gives_same_sample(make_root, model) -> None:
    info = information_set(ORIGIN, make_root())
    samples = [SIMULATORS[model](info, np.random.default_rng(9)) for _ in range(2)]
    np.testing.assert_array_equal(*samples)
    assert samples[0].shape == (10_000,)
