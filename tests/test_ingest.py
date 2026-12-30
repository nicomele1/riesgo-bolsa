import json
from datetime import date

import duckdb
import pandas as pd
import pytest

from riesgo_bolsa import ingest
from riesgo_bolsa.ingest import build_database, ingest_metric, month_ranges

SPEC = ("AporEner", "Sistema", "daily")


def payload(days: int, value: float = 1.0) -> dict:
    return {
        "Items": [
            {"Date": f"2024-01-{d:02d}", "DailyEntities": [{"Id": "Sistema", "Value": value}]}
            for d in range(1, days + 1)
        ]
    }


def test_month_ranges_are_clipped_and_non_overlapping() -> None:
    ranges = month_ranges(date(2024, 1, 15), date(2024, 3, 2))
    assert ranges == [
        (date(2024, 1, 15), date(2024, 1, 31)),
        (date(2024, 2, 1), date(2024, 2, 29)),
        (date(2024, 3, 1), date(2024, 3, 2)),
    ]


def test_incomplete_month_is_requested_again_and_archived(tmp_path, monkeypatch) -> None:
    responses = [payload(17), payload(31, 2.0)]
    calls = []

    def fake(*args):
        calls.append(args)
        return responses[len(calls) - 1]

    monkeypatch.setattr(ingest, "_request", fake)
    ingest_metric(tmp_path, "hydro_daily", SPEC, date(2024, 1, 1), date(2024, 1, 18), 0)
    output = ingest_metric(tmp_path, "hydro_daily", SPEC, date(2024, 1, 1), date(2024, 1, 31), 0)
    assert len(calls) == 2
    assert len(pd.read_parquet(output)) == 31
    archived = list((tmp_path / "data/raw/hydro_daily/versions").glob("2024-01.*.json"))
    assert [len(json.loads(p.read_text())["Items"]) for p in archived] == [17]
    first = output.read_bytes()
    ingest_metric(tmp_path, "hydro_daily", SPEC, date(2024, 1, 1), date(2024, 1, 31), 0)
    assert len(calls) == 2, "a complete month must come from the cache"
    assert output.read_bytes() == first


def test_shorter_response_never_replaces_the_cache(tmp_path, monkeypatch) -> None:
    responses = iter([payload(20), payload(5)])
    monkeypatch.setattr(ingest, "_request", lambda *a: next(responses))
    for _ in range(2):
        output = ingest_metric(tmp_path, "hydro_daily", SPEC, date(2024, 1, 1), date(2024, 1, 31), 0)
    assert len(pd.read_parquet(output)) == 20


def test_metadata_has_one_row_per_key(tmp_path) -> None:
    (tmp_path / "data/raw").mkdir(parents=True)
    (tmp_path / "data/processed").mkdir(parents=True)
    (tmp_path / "data/raw/xm_catalog.json").write_text("{}")
    for _ in range(3):
        database = build_database(tmp_path)
    with duckdb.connect(str(database), read_only=True) as connection:
        assert connection.execute("SELECT count(*) FROM ingestion_metadata").fetchone() == (1,)


def test_suite_has_no_network() -> None:
    with pytest.raises(Exception, match="network"):
        ingest.requests.get(ingest.ONI_URL, timeout=1)
