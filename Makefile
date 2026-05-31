.PHONY: help venv lint format format-check type-check test test-unit test-verbose check clean

help:
	@echo "Available targets:"
	@echo "  make venv         - Create a virtual environment and install dependencies"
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
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -e ".[dev]"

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
	python -m src.main

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	rm -rf build/ dist/ .coverage
	@if [ -f ./output/cache.db ]; then cp ./output/cache.db ./output/cache.db.$$(date +%Y%m%d_%H%M%S).bak; fi
	rm -f ./output/cache.db



