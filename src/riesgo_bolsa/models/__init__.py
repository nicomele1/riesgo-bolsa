"""Forecasting models."""

from riesgo_bolsa.models.advanced import m2_mean_reversion, m3_regimes
from riesgo_bolsa.models.baselines import m0_climatology, m1_block_bootstrap

SIMULATORS = {
    "M0": m0_climatology,
    "M1": m1_block_bootstrap,
    "M2": m2_mean_reversion,
    "M3": m3_regimes,
}
