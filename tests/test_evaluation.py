import numpy as np
import pytest
from scipy.stats import chi2, norm

from riesgo_bolsa.evaluation import (
    block_bootstrap_interval,
    es_test,
    independence_statistic,
    kupiec_statistic,
    markov_hits,
    power_table,
    var_tests,
)


def test_kupiec_calculated_by_hand() -> None:
    expected = -2 * (
        90 * np.log(0.95) + 10 * np.log(0.05) - 90 * np.log(0.90) - 10 * np.log(0.10)
    )
    assert kupiec_statistic(10, 100, 0.05) == pytest.approx(expected)
    assert kupiec_statistic(5, 100, 0.05) == pytest.approx(0.0, abs=1e-12)
    assert kupiec_statistic(0, 100, 0.05) == pytest.approx(-200 * np.log(0.95))


def test_independence_calculated_by_hand() -> None:
    # Transitions of 0,0,1,1,0,0: n00=2, n01=1, n10=1, n11=1.
    null = 3 * np.log(3 / 5) + 2 * np.log(2 / 5)
    free = 2 * np.log(2 / 3) + np.log(1 / 3) + 2 * np.log(1 / 2)
    assert independence_statistic([0, 0, 1, 1, 0, 0]) == pytest.approx(-2 * (null - free))
    assert independence_statistic(np.zeros(20)) == 0.0


def test_clustered_exceptions_are_detected() -> None:
    hits = np.zeros(100, dtype=bool)
    hits[40:46] = True
    result = var_tests(hits, 0.05)
    assert result["exceptions"] == 6
    assert result["kupiec_p"] > 0.5
    assert result["independence_p"] < 0.01


def test_markov_hits_have_the_requested_rates() -> None:
    hits = markov_hits(0.1, 0.5, 200, 2_000, np.random.default_rng(1))
    assert hits.mean() == pytest.approx(0.1, abs=0.01)
    assert hits[:, 1:][hits[:, :-1]].mean() == pytest.approx(0.5, abs=0.02)


def test_power_grows_with_the_error_and_matches_the_binomial_size() -> None:
    table = power_table(95, 0.05, seed=1)
    rejects = [row["kupiec_rejects"] for row in table[:5]]
    assert rejects[1:] == sorted(rejects[1:]) and rejects[-1] > 0.9
    draws = np.random.default_rng(2).binomial(95, 0.05, 50_000)
    size = (kupiec_statistic(draws, 95, 0.05) > chi2.ppf(0.95, 1)).mean()
    assert rejects[0] == pytest.approx(size, abs=0.01)


def test_block_bootstrap_interval_covers_and_widens_with_dependence() -> None:
    constant = block_bootstrap_interval(np.full(50, 3.0), 6, seed=1)
    assert constant == (3.0, 3.0)
    x = np.repeat(np.random.default_rng(3).normal(size=20), 6)
    narrow, wide = (np.diff(block_bootstrap_interval(x, b, seed=1))[0] for b in (1, 6))
    assert wide > 1.5 * narrow


def test_es_test_accepts_the_true_model_and_rejects_a_thin_tail() -> None:
    rng = np.random.default_rng(6)
    size, alpha = 300, 0.95
    var = np.full(size, 100 + 10 * norm.ppf(alpha))
    es = np.full(size, 100 + 10 * norm.pdf(norm.ppf(alpha)) / (1 - alpha))
    simulated = rng.normal(100, 10, (size, 4_000))
    good = es_test(rng.normal(100, 10, size), simulated, var, es, alpha)
    bad = es_test(rng.normal(100, 20, size), simulated, var, es, alpha)
    assert good["es_p"] > 0.05
    assert bad["es_p"] < 0.01 and bad["es_z2"] < 0
