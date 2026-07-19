.PHONY: install dev lint format typecheck test test-cov run run-api run-ui clean db-init

install:
	pip install -e .

dev:
	pip install -e ".[dev]"

lint:
	ruff check backend/ tests/

format:
	black backend/ tests/
	ruff check --fix backend/ tests/

typecheck:
	mypy backend/

test:
	python -m pytest tests/ -v

test-cov:
	python -m pytest tests/ -v --cov=backend --cov-report=term-missing --cov-report=html

run:
	python -m backend.main

run-api:
	uvicorn backend.api.app:create_app --factory --reload --host 0.0.0.0 --port 8000

run-ui:
	streamlit run frontend/app.py

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .mypy_cache .ruff_cache dist build *.egg-info htmlcov .coverage

db-init:
	python -c "from backend.models.database import init_db; import asyncio; asyncio.run(init_db())"
