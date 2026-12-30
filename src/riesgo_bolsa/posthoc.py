"""Corrected models on the reserved months: a later correction, not a confirmatory test."""

from __future__ import annotations

from pathlib import Path

from riesgo_bolsa.backtest import run_origins, write_tables
from riesgo_bolsa.config import PROJECT_ROOT, load_assumptions
from riesgo_bolsa.periods import final_origins

PREFIX = "posthoc_correction"


def ensure_not_executed(output: Path) -> None:
    """Refuse a second run."""
    if any(output.glob(f"{PREFIX}_*")):
        raise SystemExit("The post-hoc correction was already executed; it is run only once")


def main() -> None:
    assumptions = load_assumptions()
    output = PROJECT_ROOT / "reports/tables"
    ensure_not_executed(output)
    result = run_origins(PROJECT_ROOT, final_origins(assumptions), assumptions)
    write_tables(result, output, PREFIX, assumptions.alpha)


if __name__ == "__main__":
    main()
