.PHONY: setup up migrate seed ingest demo test lint typecheck security evaluate down export-graph

setup:
	python -m pip install -r requirements.txt

up:
	docker compose up -d postgres api ui

migrate:
	python -m scripts.seed_database

seed:
	python -m scripts.seed_database

ingest:
	python -m scripts.ingest_runbooks

demo:
	python scripts/run_demo.py --decision approved

test:
	python -m unittest discover -s tests -p "test_*.py"

lint:
	python -m compileall incident_copilot scripts tests

typecheck:
	python -m compileall incident_copilot scripts tests

security:
	python -m unittest tests.security.test_security

evaluate:
	python scripts/evaluate.py

export-graph:
	python scripts/export_graph.py

down:
	docker compose down

