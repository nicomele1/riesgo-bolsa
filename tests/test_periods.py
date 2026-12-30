from dataclasses import replace

import pandas as pd
import pytest

from riesgo_bolsa.config import load_assumptions
from riesgo_bolsa.periods import HORIZON, backtest_origins, final_origins, reserved_period


def test_reserved_period_is_the_one_of_the_original_final_run() -> None:
    assumptions = load_assumptions()
    origins = final_origins(assumptions)
    assert (origins[0], origins[-1], len(origins)) == (
        pd.Timestamp("2024-12-01"),
        pd.Timestamp("2026-11-01"),
        24,
    )
    assert backtest_origins(assumptions)[-1] == pd.Timestamp("2024-11-01")


@pytest.mark.parametrize("cutoff", ["2026-11-30", "2027-01-31", "2027-02-28", "2026-02-28"])
def test_no_backtest_window_enters_the_reserved_period(cutoff) -> None:
    assumptions = replace(load_assumptions(), cutoff_date=pd.Timestamp(cutoff))
    start = reserved_period(assumptions).start
    backtest = backtest_origins(assumptions)
    assert all(o + pd.Timedelta(days=HORIZON - 1) < start for o in backtest)
    assert not set(backtest) & set(final_origins(assumptions))


def test_february_origin_is_dropped_when_reserve_starts_in_march() -> None:
    assumptions = replace(load_assumptions(), cutoff_date=pd.Timestamp("2027-02-28"))
    assert reserved_period(assumptions).start == pd.Timestamp("2025-03-01")
    assert backtest_origins(assumptions)[-1] == pd.Timestamp("2025-01-01")
