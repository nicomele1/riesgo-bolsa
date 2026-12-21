"""Incremental, cached ingestion from the public XM API."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import requests

API_URL = "https://servapibi.xm.com.co"
DEFAULT_METRICS = {
    "price_hourly": ("PrecBolsNaci", "Sistema", "hourly"),
    "demand_hourly": ("DemaCome", "Sistema", "hourly"),
    "hydro_daily": ("AporEner", "Sistema", "daily"),
    "reservoir_daily": ("VoluUtilDiarEner", "Sistema", "daily"),
    "contract_price_daily": ("PrecPromCont", "Sistema", "daily"),
}


def month_ranges(start: date, end: date) -> list[tuple[date, date]]:
    """Return non-overlapping calendar-month ranges clipped to ``start`` and ``end``."""
    result: list[tuple[date, date]] = []
    cursor = start.replace(day=1)
    while cursor <= end:
        next_month = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        month_end = min(end, next_month - timedelta(days=1))
        result.append((max(start, cursor), month_end))
        cursor = next_month
    return result


def _request(metric: str, entity: str, endpoint: str, start: date, end: date) -> dict[str, Any]:
    body = {
        "MetricId": metric,
        "StartDate": start.isoformat(),
        "EndDate": end.isoformat(),
        "Entity": entity,
        "Filter": [],
    }
    response = requests.post(f"{API_URL}/{endpoint}", json=body, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if "Items" not in payload:
        raise RuntimeError(f"XM returned no Items for {metric}: {payload}")
    return payload


def _hash_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def fetch_catalog(root: Path) -> Path:
    """Fetch and cache the current XM metric catalog."""
    target = root / "data" / "raw" / "xm_catalog.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    response = requests.post(
        f"{API_URL}/Lists",
        json={"MetricId": "ListadoMetricas"},
        timeout=60,
    )
    response.raise_for_status()
    content = response.content
    if not target.exists() or target.read_bytes() != content:
        target.write_bytes(content)
    return target


def _flatten(payload: dict[str, Any], endpoint: str) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    entity_key = "HourlyEntities" if endpoint == "hourly" else "DailyEntities"
    for item in payload["Items"]:
        for entity in item.get(entity_key, []):
            values = entity.get("Values", {})
            if endpoint == "hourly":
                for hour in range(1, 25):
                    value = values.get(f"Hour{hour:02d}")
                    rows.append({
                        "date": item["Date"],
                        "hour": hour,
                        "value": value,
                        "entity_id": entity.get("Id"),
                    })
            else:
                rows.append({
                    "date": item["Date"],
                    "value": entity.get("Value"),
                    "entity_id": entity.get("Id"),
                })
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["date"] = pd.to_datetime(frame["date"], utc=False)
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    if endpoint == "hourly":
        frame["timestamp"] = frame["date"] + pd.to_timedelta(frame["hour"] - 1, unit="h")
        frame = frame.drop(columns=["date", "hour"])
    return frame.sort_values(["timestamp"] if endpoint == "hourly" else ["date"]).reset_index(drop=True)


def ingest_metric(root: Path, name: str, spec: tuple[str, str, str], start: date, end: date) -> Path:
    """Fetch one metric by month and write its processed Parquet table."""
    metric, entity, endpoint = spec
    raw_dir = root / "data" / "raw" / name
    processed_dir = root / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    frames: list[pd.DataFrame] = []
    for chunk_start, chunk_end in month_ranges(start, end):
        path = raw_dir / f"{chunk_start:%Y-%m}.json"
        if path.exists():
            payload = json.loads(path.read_text())
        else:
            payload = _request(metric, entity, endpoint, chunk_start, chunk_end)
            content = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
            if not path.exists() or _hash_bytes(path.read_bytes()) != _hash_bytes(content):
                path.write_bytes(content)
            time.sleep(1.0)
        frames.append(_flatten(payload, endpoint))
    result = pd.concat(frames, ignore_index=True).drop_duplicates()
    output = processed_dir / f"{name}.parquet"
    result.to_parquet(output, index=False)
    return output


def build_database(root: Path) -> Path:
    """Create a local DuckDB database with views over processed Parquet files."""
    database = root / "data" / "processed" / "riesgo_bolsa.duckdb"
    connection = duckdb.connect(str(database))
    try:
        for name in DEFAULT_METRICS:
            parquet = root / "data" / "processed" / f"{name}.parquet"
            if parquet.exists():
                parquet_literal = str(parquet).replace("'", "''")
                connection.execute(
                    f"CREATE OR REPLACE VIEW {name} AS SELECT * FROM read_parquet('{parquet_literal}')"
                )
        connection.execute("CREATE TABLE IF NOT EXISTS ingestion_metadata (key VARCHAR, value VARCHAR)")
        connection.execute(
            "INSERT INTO ingestion_metadata VALUES ('catalog_sha256', ?)",
            [_hash_bytes((root / "data" / "raw" / "xm_catalog.json").read_bytes())],
        )
    finally:
        connection.close()
    return database


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=date.fromisoformat, default=date(2010, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    catalog = fetch_catalog(root)
    print(f"catalog={catalog}")
    for name, spec in DEFAULT_METRICS.items():
        output = ingest_metric(root, name, spec, args.start, args.end)
        print(f"{name}={output}")
    print(f"database={build_database(root)}")


if __name__ == "__main__":
    main()
