"""Target window of a forecast."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from riesgo_bolsa.information import InformationSet
from riesgo_bolsa.periods import HORIZON


@dataclass(frozen=True)
class Target:
    """Days whose average price is forecast."""

    start: pd.Timestamp
    days: int = HORIZON

    def skipped_steps(self, info: InformationSet) -> int:
        """Return simulated days between the last known price and the target window.

        They include the publication lag, so step one of a path is the first unknown day.
        """
        skipped = (self.start - info.daily["day"].iloc[-1]).days - 1
        if skipped < 0:
            raise ValueError("The target window starts before the last known price")
        return skipped


def resolve_target(info: InformationSet, target: Target | None) -> Target:
    """Default to the 30 days that start at the origin."""
    return target or Target(start=info.origin_date)
