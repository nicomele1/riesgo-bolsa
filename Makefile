.PHONY: setup data test lint

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -e '.[dev]'

data:
	.venv/bin/python -m riesgo_bolsa.ingest --start 2015-01-01 --end $$(date -u +%F)

explore:
	.venv/bin/python -m riesgo_bolsa.explore

backtest:
	.venv/bin/python -m riesgo_bolsa.backtest

risk:
	.venv/bin/python -m riesgo_bolsa.risk_report

crisis:
	.venv/bin/python -m riesgo_bolsa.crisis

final:
	.venv/bin/python -m riesgo_bolsa.final

test:
	.venv/bin/python -m pytest -q

lint:
	.venv/bin/python -m ruff check .
