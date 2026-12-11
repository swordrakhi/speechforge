PY ?= python

.PHONY: help install corpus train evaluate test test-ml test-backend lint frontend up down fixtures bench tf-validate

help:
	@echo "install       install ml + backend (editable) and frontend deps"
	@echo "corpus        build the 12.5k-sample training corpus"
	@echo "train         train SpeechForgeNet and export artifacts"
	@echo "evaluate      evaluate the exported model on the held-out test split"
	@echo "test          run all test suites"
	@echo "up / down     start / stop the docker compose stack"
	@echo "fixtures      synthesize WAV speech fixtures (Windows: scripts/make_fixtures.ps1)"
	@echo "bench         replay WAV fixtures through /ws/live and report stop->feedback latency"

install:
	$(PY) -m pip install torch --index-url https://download.pytorch.org/whl/cpu
	$(PY) -m pip install -e "ml[train,dev]" -e "backend[dev]"
	cd frontend && npm ci

corpus:
	$(PY) -m speechforge_ml.data.build_corpus --out ml/data/corpus

train:
	$(PY) -m speechforge_ml.train --corpus ml/data/corpus --out ml/artifacts

evaluate:
	$(PY) -m speechforge_ml.evaluate --corpus ml/data/corpus --artifacts ml/artifacts

test: test-ml test-backend
	cd frontend && npm test

test-ml:
	$(PY) -m pytest ml/tests -q

test-backend:
	$(PY) -m pytest backend/tests -q

lint:
	$(PY) -m ruff check ml backend scripts
	cd frontend && npm run lint && npm run typecheck

up:
	docker compose up --build -d

down:
	docker compose down

fixtures:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/make_fixtures.ps1

bench:
	$(PY) scripts/bench_latency.py --base http://localhost:8080 --fixtures scripts/fixtures --runs 3

tf-validate:
	cd infra/terraform && terraform fmt -check -recursive && terraform init -backend=false && terraform validate
