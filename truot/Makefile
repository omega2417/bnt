.PHONY: install dev test lint typecheck model factorial exp-a exp-b analyze figures clean all

install:
	pip install -e .

dev:
	pip install -e ".[all]"

test:
	pytest tests/unit/ -v --tb=short

test-integration:
	pytest tests/integration/ -v --tb=short -m integration

test-all:
	pytest tests/ -v --tb=short

lint:
	ruff check truot/

typecheck:
	mypy truot/ --ignore-missing-imports

model:
	truot model check --all

factorial:
	truot model factorial --output data/factorial_results.json

exp-a:
	truot experiment a --reps 3 --output data/

exp-b:
	truot experiment b --uninterrupted 300 --kills 600 --output data/

analyze:
	truot analyze a --input data/exp_a_trials.jsonl
	truot analyze b --input data/exp_b_trials.jsonl

figures:
	cd figures && for i in 1 2 3 4 5 6 7 8 9; do python fig$$i.py; done

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

all: model factorial exp-a exp-b analyze
