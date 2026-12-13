.PHONY: help venv sync-tts lint format format-check type-check test test-unit test-tts test-verbose check clean

help:
	@echo "Available targets:"
	@echo "  make venv         - Sync the main environment with uv (incl. dev extras)"
	@echo "  make sync-tts     - Sync the tts_server environment with uv (incl. dev extras)"
	@echo "  make lint         - Run ruff linter"
	@echo "  make format       - Format code with black"
	@echo "  make format-check - Check formatting without modifying"
	@echo "  make type-check   - Run mypy type checking"
	@echo "  make test         - Run all tests"
	@echo "  make test-unit    - Run unit tests only"
	@echo "  make test-integration - Run integration tests"
	@echo "  make test-functional - Run functional tests"
	@echo "  make test-e2e     - Run end-to-end tests"
	@echo "  make test-verbose - Run all tests with verbose output"
	@echo "  make check        - Run all quality checks (lint + format-check + type-check)"
	@echo "  make run          - Run the podcast generation pipeline"
	@echo "  make clean        - Remove generated files and caches"

venv:
	uv sync --extra dev

sync-tts:
	uv sync --project tts_server --extra dev

lint:
	ruff check .

format:
	black .
	ruff check --fix .

format-check:
	black --check .

type-check:
	mypy .

test:
	pytest -s --log-cli-level=INFO 

test-unit:
	pytest -s --log-cli-level=INFO tests/unit

test-tts:
	uv run --project tts_server pytest tts_server/tests -q

test-integration:
	pytest -s --log-cli-level=INFO tests/integration -v

test-functional:
	pytest -s --log-cli-level=INFO tests/functional -v

test-e2e:
	pytest -s --log-cli-level=INFO tests/e2e -v -m e2e

test-verbose:
	pytest -s --log-cli-level=INFO -v

check: lint format-check type-check test-unit

run:
	uv run python -m src.main

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	rm -rf build/ dist/ .coverage
	@if [ -f ./output/cache.db ]; then cp ./output/cache.db ./output/cache.db.$$(date +%Y%m%d_%H%M%S).bak; fi
	rm -f ./output/cache.db



