.PHONY: all install test v0 v1 v2 v3 v4 v5 v6 report clean data

PYTHON := python3 -I
PYTEST := $(PYTHON) -m pytest

all: install test v0 v1 v2 v3 v4 v5 v6 report

install:
	pip install -e ".[dev]"

test:
	$(PYTEST) tests/ -v

v0:
	$(PYTHON) -m okicr.experiments.v0_regression

v1:
	$(PYTHON) -m okicr.experiments.v1_coverage

v2:
	$(PYTHON) -m okicr.experiments.v2_metric

v3:
	$(PYTHON) -m okicr.experiments.v3_trust

v4:
	$(PYTHON) -m okicr.experiments.v4_temporal

v5:
	$(PYTHON) -m okicr.experiments.v5_sensitivity

v6:
	$(PYTHON) -m okicr.experiments.v6_alternatives

report:
	$(PYTHON) -m okicr.report.generate

data:
	@echo "Завантаження датасетів..."
	@echo "Великі дані (AIT-LDSv2, UWF-ZeekData22) завантажуються окремо."

clean:
	rm -rf data/raw/* data/interim/* data/processed/*
	rm -rf results/*.json results/*.csv results/*.png
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name '*.pyc' -delete 2>/dev/null || true
