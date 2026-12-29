# AgriVed — common tasks
PY ?= python3
PORT ?= 8000

.PHONY: help install train serve dev test lint fmt report samples clean

help:  ## Show this help
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

install:  ## Install runtime + dev dependencies
	$(PY) -m pip install -r requirements-dev.txt

train:  ## Retrain both models (crop ~40 s, maize ~5 min on 2 cores)
	$(PY) -m ml.train_crop
	$(PY) -m ml.train_disease --workers 2
	$(PY) -m ml.make_samples
	$(PY) -m ml.evaluate

serve:  ## Run the API + frontend on http://0.0.0.0:$(PORT)
	$(PY) run.py --port $(PORT)

dev:  ## Run with auto-reload
	$(PY) run.py --port $(PORT) --reload

test:  ## Run the test-suite
	$(PY) -m pytest tests

lint:  ## Lint Python sources
	ruff check backend ml tests run.py

fmt:  ## Format Python (black) and frontend (prettier)
	black backend ml tests run.py
	npx --yes prettier@3 --write "frontend/**/*.{js,css,html}"

report:  ## Regenerate docs/results.md from models/metrics.json
	$(PY) -m ml.evaluate

samples:  ## Re-export the demo leaf images
	$(PY) -m ml.make_samples

clean:  ## Remove caches (keeps trained models)
	rm -rf .pytest_cache .ruff_cache **/__pycache__ __pycache__
