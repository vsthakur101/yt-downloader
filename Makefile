.PHONY: install dev lint typecheck test cov check clean build audit

install:
	uv sync

dev:
	uv sync --all-extras

lint:
	uv run ruff check src/ tests/

fmt:
	uv run ruff check --fix src/ tests/

typecheck:
	uv run mypy src/

test:
	uv run pytest -q

cov:
	uv run pytest -q --cov=src/ytdl --cov-report=term-missing

check: lint typecheck test

build:
	uv build

audit:
	uv export --format requirements-txt --no-dev --no-emit-project -o requirements.txt
	uvx pip-audit -r requirements.txt
	rm -f requirements.txt

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov dist build *.egg-info
