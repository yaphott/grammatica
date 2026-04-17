APP_NAME := grammatica
EXTENDED_LINE_LENGTH := 140

PYTHON ?= python3
PYTEST_TARGET ?= tests
PYTEST_WORKERS ?= logical

.PHONY: install install-dev test coverage lint format build

install:
	${PYTHON} -m pip install .

install-dev:
	${PYTHON} -m pip install -e .

test:
	@echo 'Running unit tests'
	PYTHONDEVMODE=1 PYTHONWARNDEFAULTENCODING=1 ${PYTHON} -m pytest -r fEs -s -n ${PYTEST_WORKERS} --dist=worksteal ${PYTEST_ARGS} ${PYTEST_TARGET}
	@echo 'Done'

coverage:
	@$(MAKE) test PYTEST_ARGS="--cov-config=pyproject.toml --cov=${APP_NAME} --cov-report=xml --cov-config=pyproject.toml"
	@echo 'Generating coverage report'
	${PYTHON} -m coverage report -m
	${PYTHON} -m coverage html
	@echo 'Done'

doctest:
	@echo 'Running doctests'
	${PYTHON} -m 'scripts.run_doctests' --raise-on-error -v
	@echo 'Done'

lint:
	@echo 'Linting code'
	${PYTHON} -m ruff check --config pyproject.toml src
	@echo 'Done'

format:
	@echo 'Formatting code'
	${PYTHON} -m isort --sp pyproject.toml src
	${PYTHON} -m isort --sp pyproject.toml --line-length ${EXTENDED_LINE_LENGTH} tests docs scripts ci
	${PYTHON} -m ruff format --config pyproject.toml src
	${PYTHON} -m ruff format --config pyproject.toml --line-length ${EXTENDED_LINE_LENGTH} tests docs scripts ci
	@echo 'Done'

build:
	@echo 'Building package'
	${PYTHON} -m hatch build
	@echo 'Done'
