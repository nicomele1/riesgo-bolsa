import pandas as pd

from riesgo_bolsa.config import load_assumptions
from riesgo_bolsa.crisis import Episode, el_nino_episodes, load_oni, peak_month, studied_episodes


def series(start: str, values: list[float]) -> pd.Series:
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="MS"))


def test_rule_needs_five_consecutive_seasons() -> None:
    oni = series("2018-01-01", [0.5] * 4 + [0.4] + [0.5] * 5 + [0.0])
    episodes = el_nino_episodes(oni)
    assert [(e.start, e.end, e.seasons) for e in episodes] == [
        (pd.Timestamp("2018-06-01"), pd.Timestamp("2018-10-01"), 5)
    ]


def test_unfinished_and_reserved_episodes_are_left_out() -> None:
    a = load_assumptions()
    assert studied_episodes(series("2024-01-01", [1.0] * 6), a) == []
    assert studied_episodes(series("2024-08-01", [1.0] * 6 + [0.0] * 3), a) == []
    assert len(studied_episodes(series("2023-01-01", [1.0] * 6 + [0.0] * 3), a)) == 1


def test_peak_is_searched_only_inside_the_episode() -> None:
    days = pd.date_range("2023-01-01", "2023-12-31")
    price = days.month.to_numpy(dtype=float)
    daily = pd.DataFrame({"day": days, "price": price})
    episode = Episode(pd.Timestamp("2023-02-01"), pd.Timestamp("2023-06-01"), 5, 1.0)
    assert peak_month(daily, episode) == pd.Timestamp("2023-06-01")


def test_oni_file_is_dated_by_central_month(tmp_path) -> None:
    path = tmp_path / "oni.txt"
    path.write_text(" SEAS  YR   TOTAL   ANOM\n  DJF 2020  27.0   0.50\n  NDJ 2020  25.0  -1.20\n")
    oni = load_oni(path)
    assert list(oni.index) == [pd.Timestamp("2020-01-01"), pd.Timestamp("2020-12-01")]
    assert oni.iloc[0] == 0.5
