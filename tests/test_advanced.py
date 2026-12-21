import numpy as np

from riesgo_bolsa.models.advanced import (
    M2Params,
    estimate_m2,
    estimate_m3,
    simulate_m2,
    simulate_m3,
)


def test_m2_recovers_simulated_persistence() -> None:
    rng = np.random.default_rng(10)
    kappa, theta = 0.25, 5.0
    values = [theta]
    for _ in range(3000):
        values.append(values[-1] + kappa * (theta - values[-1]) + rng.normal(0, 0.05))
    fitted = estimate_m2(np.asarray(values))
    assert abs(fitted.kappa - kappa) < 0.05
    assert abs(fitted.theta - theta) < 0.15


def test_m2_simulation_shape_and_m3_recovery() -> None:
    rng = np.random.default_rng(11)
    params = M2Params(0.2, 5.0, 0.1, 0.02, 0.3, 0.1)
    assert simulate_m2(np.array([5.0]), params, rng).shape == (10_000,)
    low = rng.normal(5.0, 0.05, 500)
    high = rng.normal(6.0, 0.05, 500)
    fitted = estimate_m3(np.concatenate([low, high]))
    assert fitted.counts.min() >= 10
    assert simulate_m3(np.array([6.0]), fitted, rng).shape == (10_000,)
