import numpy as np
import pandas as pd
import pytest

from riesgo_bolsa.backtest import hedge_history, run_origins, score_row, target_window, write_tables
from riesgo_bolsa.config import load_assumptions
from riesgo_bolsa.information import information_set
from riesgo_bolsa.losses import unit_losses
from riesgo_bolsa.market import realized_daily
from riesgo_bolsa.models.baselines import joint_history
from riesgo_bolsa.posthoc import ensure_not_executed
from riesgo_bolsa.risk_report import resample_history


def test_backtest_runs_from_end_to_end_and_repeats(make_root, tmp_path) -> None:
    root, a = make_root(), load_assumptions()
    origins = list(pd.date_range("2021-01-01", periods=3, freq="MS"))
    first, second = (run_origins(root, origins, a) for _ in range(2))
    pd.testing.assert_frame_equal(first.scores, second.scores)
    assert len(first.scores) == 12 and first.cost_draws.shape == (3, 10_000)
    row = first.risk.iloc[0]
    window = target_window(realized_daily(root), origins[0])
    k = information_set(origins[0], root).contract_price
    expected = unit_losses(
        window["price"].to_numpy()[None], window["demand"].to_numpy()[None], k, 0.0
    )[0]
    assert row["realized_loss"] == pytest.approx(expected)
    energy = window["demand"].sum() * a.demand_fraction
    assert row["realized_loss_cop"] == pytest.approx(expected * energy)
    hedge = hedge_history(first, a)
    assert (hedge[["no_coverage", "partial", "full_coverage"]].sum(axis=1) == 3).all()
    write_tables(first, tmp_path / "out", "backtest", a.alpha)
    summary = pd.read_csv(tmp_path / "out/backtest_model_summary.csv").set_index("model")
    assert summary.loc["M1", "crps_minus_m1"] == 0
    with pytest.raises(SystemExit):
        write_tables(first, tmp_path / "out", "posthoc_correction", a.alpha)
        ensure_not_executed(tmp_path / "out")


def test_score_row_by_hand() -> None:
    row = score_row(np.array([400.0, 600.0]), 550.0)
    assert (row["pit"], row["inside_90"], row["brier"]) == (0.5, 1.0, 0.25)


def test_incomplete_window_is_an_error(make_root) -> None:
    daily = realized_daily(make_root(days=100))
    with pytest.raises(ValueError, match="Incomplete"):
        target_window(daily, daily["day"].iloc[-5])


def test_history_resampling_keeps_pairs(make_root) -> None:
    history = joint_history(information_set("2021-03-01", make_root()))
    pairs = set(zip(history.price_changes, history.demand_shocks, strict=True))
    new = resample_history(history, np.random.default_rng(1))
    assert set(zip(new.price_changes, new.demand_shocks, strict=True)) <= pairs
