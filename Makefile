.PHONY: help venv lint format typecheck test check clean lint-extension smoke

VENV ?= .venv
PY := $(VENV)/bin/python

help:  ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

venv:  ## Create the development environment (uses the system's python3-gi)
	python3 -m venv --system-site-packages $(VENV)
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -e '.[dev]'

lint:  ## Lint and check formatting
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

format:  ## Format the code
	$(PY) -m ruff check --fix .
	$(PY) -m ruff format .

typecheck:  ## Static type checking
	$(PY) -m mypy src tests

test:  ## Run the tests with coverage
	$(PY) -m pytest --cov --cov-report=term-missing

lint-extension:  ## Lint the GNOME Shell extension (needs Node.js)
	npm run lint

smoke:  ## Load the extension in a headless GNOME Shell
	tests/shell/smoke.sh

check: lint typecheck test  ## Everything CI runs for Python

clean:  ## Remove build and cache files
	rm -rf build dist .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov src/*.egg-info
