"""Single definition of the evaluation periods."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from riesgo_bolsa.config import Assumptions

HORIZON = 30
WARMUP_YEARS = 2


@dataclass(frozen=True)
class ReservedPeriod:
    """Months held out for the one-shot final evaluation."""

    start: pd.Timestamp
    end: pd.Timestamp


def reserved_period(assumptions: Assumptions) -> ReservedPeriod:
    """Return the reserved months, fixed by the configured cutoff and not by the data."""
    last_month = assumptions.cutoff_date.to_period("M")
    start = (last_month - assumptions.final_months + 1).to_timestamp()
    return ReservedPeriod(start=start, end=assumptions.cutoff_date)


def backtest_origins(assumptions: Assumptions) -> list[pd.Timestamp]:
    """Return monthly origins whose whole target window ends before the reserved period."""
    first = assumptions.start_date + pd.DateOffset(years=WARMUP_YEARS)
    reserve = reserved_period(assumptions).start
    origins = pd.date_range(first, reserve, freq="MS")
    return [o for o in origins if o + pd.Timedelta(days=HORIZON - 1) < reserve]


def final_origins(assumptions: Assumptions) -> list[pd.Timestamp]:
    """Return the monthly origins of the reserved period with a complete target window."""
    period = reserved_period(assumptions)
    origins = pd.date_range(period.start, period.end, freq="MS")
    return [o for o in origins if o + pd.Timedelta(days=HORIZON - 1) <= period.end]
