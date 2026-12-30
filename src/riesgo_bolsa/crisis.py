"""Illustrative forecasts of the price peak of each El Niño episode."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from riesgo_bolsa.backtest import origin_rng, target_window
from riesgo_bolsa.config import PROJECT_ROOT, Assumptions, load_assumptions
from riesgo_bolsa.information import information_set
from riesgo_bolsa.market import realized_daily
from riesgo_bolsa.models import SIMULATORS
from riesgo_bolsa.models.target import Target
from riesgo_bolsa.periods import reserved_period

SEASONS = ("DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ")
ONI_THRESHOLD = 0.5
MIN_SEASONS = 5


@dataclass(frozen=True)
class Episode:
    """One El Niño episode, dated by the central months of its ONI seasons."""

    start: pd.Timestamp
    end: pd.Timestamp
    seasons: int
    max_anomaly: float

    @property
    def name(self) -> str:
        return f"{self.start.year}-{self.end.year}"


def load_oni(path: Path) -> pd.Series:
    """Read the NOAA CPC file as a series indexed by the central month of each season."""
    frame = pd.read_csv(path, sep=r"\s+")
    months = [
        pd.Timestamp(year=int(year), month=SEASONS.index(season) + 1, day=1)
        for season, year in zip(frame["SEAS"], frame["YR"], strict=True)
    ]
    return pd.Series(frame["ANOM"].to_numpy(dtype=float), index=pd.DatetimeIndex(months))


def el_nino_episodes(oni: pd.Series) -> list[Episode]:
    """Return runs of at least five consecutive seasons with anomaly >= 0.5."""
    warm = oni >= ONI_THRESHOLD
    runs = warm.ne(warm.shift()).cumsum()[warm]
    return [
        Episode(group.index[0], group.index[-1], len(group), float(oni[group.index].max()))
        for _, group in runs.groupby(runs)
        if len(group) >= MIN_SEASONS
    ]


def studied_episodes(oni: pd.Series, a: Assumptions) -> list[Episode]:
    """Keep the finished episodes inside the sample and outside the reserved period."""
    limit = min(reserved_period(a).start, oni.index[-1])
    return [e for e in el_nino_episodes(oni) if e.end >= a.start_date and e.end < limit]


def peak_month(daily: pd.DataFrame, episode: Episode) -> pd.Timestamp:
    """Return the month with the highest mean price inside the episode."""
    end = episode.end + pd.offsets.MonthEnd(0)
    window = daily[(daily["day"] >= episode.start) & (daily["day"] <= end)]
    monthly = window.groupby(window["day"].dt.to_period("M"))["price"].mean()
    return monthly.idxmax().to_timestamp()


def run(root: Path, a: Assumptions) -> pd.DataFrame:
    """Forecast the peak month itself one, two and three months before it starts."""
    daily = realized_daily(root)
    rows = []
    for episode in studied_episodes(load_oni(root / "data/raw/noaa_oni.txt"), a):
        peak = peak_month(daily, episode)
        target = Target(peak, peak.days_in_month)
        observed = float(target_window(daily, peak, target.days)["price"].mean())
        for lead in (3, 2, 1):
            origin = peak - pd.DateOffset(months=lead)
            info = information_set(origin, root)
            for model, simulator in SIMULATORS.items():
                samples = simulator(info, origin_rng(origin, model), target)
                p05, p50, p95 = np.quantile(samples, [0.05, 0.5, 0.95])
                rows.append(
                    {"episode": episode.name, "seasons": episode.seasons,
                     "max_oni": episode.max_anomaly, "peak_month": f"{peak:%Y-%m}",
                     "lead_months": lead, "origin": origin.date(),
                     "history_days": len(info.daily), "model": model,
                     "observed_mean_price": observed, "p05": p05, "p50": p50, "p95": p95,
                     "probability_at_least_observed": float(np.mean(samples >= observed))}
                )
    return pd.DataFrame(rows)


def main() -> None:
    output = PROJECT_ROOT / "reports/tables/crisis_forecasts.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    frame = run(PROJECT_ROOT, load_assumptions())
    frame.to_csv(output, index=False)
    print(frame.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
