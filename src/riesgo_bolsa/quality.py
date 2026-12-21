"""Data quality checks used by ingestion and tests."""

from __future__ import annotations

import pandas as pd


def duplicate_count(frame: pd.DataFrame, keys: list[str]) -> int:
    """Count duplicated observations under ``keys``."""
    return int(frame.duplicated(keys).sum())


def missing_hour_count(frame: pd.DataFrame) -> int:
    """Count missing hourly observations between the first and last timestamp."""
    if frame.empty or "timestamp" not in frame:
        return 0
    expected = pd.date_range(frame["timestamp"].min(), frame["timestamp"].max(), freq="h")
    observed = pd.DatetimeIndex(frame["timestamp"].drop_duplicates())
    return len(expected.difference(observed))


def basic_checks(frame: pd.DataFrame, hourly: bool) -> dict[str, int]:
    """Return non-destructive quality indicators for a metric table."""
    keys = ["timestamp"] if hourly else ["date"]
    return {
        "rows": len(frame),
        "duplicates": duplicate_count(frame, keys),
        "null_values": int(frame["value"].isna().sum()),
        "missing_hours": missing_hour_count(frame) if hourly else 0,
    }
