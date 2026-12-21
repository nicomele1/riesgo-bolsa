from datetime import date

from riesgo_bolsa.ingest import month_ranges


def test_month_ranges_are_clipped_and_non_overlapping() -> None:
    ranges = month_ranges(date(2024, 1, 15), date(2024, 3, 2))
    assert ranges == [
        (date(2024, 1, 15), date(2024, 1, 31)),
        (date(2024, 2, 1), date(2024, 2, 29)),
        (date(2024, 3, 1), date(2024, 3, 2)),
    ]
