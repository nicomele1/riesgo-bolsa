.PHONY: setup data explore backtest risk crisis final posthoc report test lint

PY := .venv/bin/python

setup:
	python3 -m venv .venv
	$(PY) -m pip install -e '.[dev]'

# The start date and the cutoff live in config/assumptions.yaml.
data:
	$(PY) -m riesgo_bolsa.ingest

explore:
	$(PY) -m riesgo_bolsa.explore

backtest:
	$(PY) -m riesgo_bolsa.backtest

risk:
	$(PY) -m riesgo_bolsa.risk_report

crisis:
	$(PY) -m riesgo_bolsa.crisis

# One-shot targets. Both refuse to run twice and neither is part of `report`.
final:
	$(PY) -m riesgo_bolsa.final

posthoc:
	$(PY) -m riesgo_bolsa.posthoc

report: explore backtest risk crisis
	$(PY) -m riesgo_bolsa.report

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .
