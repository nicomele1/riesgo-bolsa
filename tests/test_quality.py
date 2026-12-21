import pandas as pd

from riesgo_bolsa.quality import basic_checks


def test_quality_detects_missing_hour() -> None:
    frame = pd.DataFrame({"timestamp": pd.to_datetime(["2024-01-01 00:00", "2024-01-01 02:00"]), "value": [1, 2]})
    result = basic_checks(frame, hourly=True)
    assert result["missing_hours"] == 1
