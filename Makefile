SHELL := /bin/bash
.DEFAULT_GOAL := help

API_DIR := api
MOBILE_DIR := mobile
VENV := $(API_DIR)/.venv
PYTHON := .venv/bin/python
PIP := $(VENV)/bin/pip
UVICORN := .venv/bin/uvicorn
ALEMBIC := .venv/bin/alembic

-include .env

API_HOST ?= 127.0.0.1
API_PORT ?= 8000
WEB_PORT ?= 8081
CONTRACT_PORT ?= 8011
CONTAINER_API_PORT ?= 8012
CONTAINER_POSTGRES_PORT ?= 55432
EXPO_PUBLIC_API_URL ?= http://127.0.0.1:8000
DATABASE_URL ?= sqlite:///./tomorrow.db
CORS_ORIGINS ?= http://localhost:8081,http://127.0.0.1:8081,http://localhost:8082,http://127.0.0.1:8082,http://localhost:4173,http://127.0.0.1:4173
JWT_SECRET ?= local-demo-only-change-before-deploy
ACCESS_TOKEN_MINUTES ?= 15
REFRESH_TOKEN_DAYS ?= 7
COOKIE_SECURE ?= false
COOKIE_SAMESITE ?= lax
AI_PROVIDER_ORDER ?= ollama,google,fallback
AI_TIMEOUT_SECONDS ?= 5
OLLAMA_BASE_URL ?= http://127.0.0.1:11434
OLLAMA_MODEL ?= gemma4:12b
OLLAMA_EMBED_MODEL ?= embeddinggemma
GOOGLE_GEMMA_MODEL ?= gemma-4-26b-a4b-it
AI_EVAL_SUITE ?= offline
DEMO_RESET_TOKEN ?= local-reset-only

export EXPO_PUBLIC_API_URL DATABASE_URL CORS_ORIGINS JWT_SECRET ACCESS_TOKEN_MINUTES
export REFRESH_TOKEN_DAYS COOKIE_SECURE COOKIE_SAMESITE AI_PROVIDER_ORDER AI_TIMEOUT_SECONDS
export OLLAMA_BASE_URL OLLAMA_MODEL OLLAMA_EMBED_MODEL GOOGLE_GEMMA_API_KEY GEMINI_API_KEY
export GOOGLE_GEMMA_MODEL
export DEMO_RESET_TOKEN

.PHONY: help bootstrap ai-bootstrap ai-eval worker-once migrate seed demo demo-lite demo-reset \
	demo-api demo-web compose-demo verify verify-api verify-mobile verify-contract \
	verify-ai verify-container e2e e2e-api e2e-web clean

help: ## Show the supported project commands.
	@awk 'BEGIN {FS = ":.*## "; printf "Tomorrow project commands\n\n"} /^[a-zA-Z0-9_-]+:.*## / {printf "  %-18s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

bootstrap: ## Install Python, mobile, and Playwright dependencies.
	@test -f .env || cp .env.example .env
	@command -v python3 >/dev/null || (echo "Python 3 is required" && exit 1)
	@command -v npm >/dev/null || (echo "Node.js 22+ and npm are required" && exit 1)
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r $(API_DIR)/requirements.txt
	cd $(MOBILE_DIR) && npm install
	npm install

ai-bootstrap: ## Verify Ollama and pull the configured local generation and embedding models.
	cd $(API_DIR) && $(PYTHON) -m app.ai_bootstrap

ai-eval: ## Run an AI gate; set AI_EVAL_SUITE=provider to exercise configured providers.
	cd $(API_DIR) && $(PYTHON) -m app.ai_eval --suite $(AI_EVAL_SUITE)

worker-once: ## Process the currently due outbox jobs once, then exit.
	cd $(API_DIR) && $(PYTHON) -m app.worker --once

migrate: ## Apply the backend database migrations.
	cd $(API_DIR) && $(ALEMBIC) upgrade head

seed: ## Idempotently add the fictional interview data.
	cd $(API_DIR) && $(PYTHON) -m app.seed

demo-reset: migrate ## Restore the deterministic demo account and data.
	cd $(API_DIR) && $(PYTHON) -m app.seed --reset

demo: demo-reset ## Run the API and Expo web app; stop both with Ctrl+C.
	@set -euo pipefail; \
	cleanup() { trap - INT TERM EXIT; for pid in $$(jobs -pr); do kill "$$pid" 2>/dev/null || true; done; }; \
	trap cleanup INT TERM EXIT; \
	(cd $(API_DIR) && $(UVICORN) app.main:app --host $(API_HOST) --port $(API_PORT)) & \
	(cd $(MOBILE_DIR) && EXPO_PUBLIC_API_URL=$(EXPO_PUBLIC_API_URL) npm run web -- --port $(WEB_PORT)) & \
	echo "Tomorrow: http://127.0.0.1:$(WEB_PORT)"; \
	echo "API docs: http://127.0.0.1:$(API_PORT)/docs"; \
	echo "Demo: demo@tomorrow.se / 1978"; \
	wait

demo-lite: demo-reset ## Run the production web export with deterministic fallback and no AI dependency.
	cd $(MOBILE_DIR) && EXPO_PUBLIC_API_URL=$(EXPO_PUBLIC_API_URL) npm run export:web
	@set -euo pipefail; \
	cleanup() { trap - INT TERM EXIT; for pid in $$(jobs -pr); do kill "$$pid" 2>/dev/null || true; done; }; \
	trap cleanup INT TERM EXIT; \
	(cd $(API_DIR) && AI_PROVIDER_ORDER=fallback $(UVICORN) app.main:app --host $(API_HOST) --port $(API_PORT)) & \
	npx serve --single $(MOBILE_DIR)/dist --listen tcp://127.0.0.1:$(WEB_PORT) --no-clipboard & \
	echo "Tomorrow lite: http://127.0.0.1:$(WEB_PORT)"; \
	echo "AI mode: deterministic fallback (no provider or internet required)"; \
	echo "Demo: demo@tomorrow.se / 1978"; \
	wait

demo-api: migrate seed ## Run only the local FastAPI service.
	cd $(API_DIR) && $(UVICORN) app.main:app --reload --host $(API_HOST) --port $(API_PORT)

demo-web: ## Run only Expo web against EXPO_PUBLIC_API_URL.
	cd $(MOBILE_DIR) && EXPO_PUBLIC_API_URL=$(EXPO_PUBLIC_API_URL) npm run web -- --port $(WEB_PORT)

compose-demo: ## Run PostgreSQL, API, and Expo web in containers.
	docker compose --profile demo up --build

verify: verify-api verify-ai verify-mobile verify-contract e2e verify-container ## Run every required quality gate.

verify-api: ## Lint, type-check, migrate, and test the FastAPI service.
	cd $(API_DIR) && .venv/bin/ruff check .
	cd $(API_DIR) && .venv/bin/mypy app
	cd $(API_DIR) && $(ALEMBIC) upgrade head
	cd $(API_DIR) && AI_PROVIDER_ORDER=fallback .venv/bin/pytest -q

verify-ai: ## Run the required deterministic AI evaluation without provider calls.
	cd $(API_DIR) && AI_PROVIDER_ORDER=fallback $(PYTHON) -m app.ai_eval --suite offline

verify-mobile: ## Lint, type-check, test, inspect, and export the Expo app.
	cd $(MOBILE_DIR) && npm run lint
	cd $(MOBILE_DIR) && npm run typecheck
	cd $(MOBILE_DIR) && npm run test:ci
	cd $(MOBILE_DIR) && npx expo-doctor
	cd $(MOBILE_DIR) && EXPO_PUBLIC_API_URL=$(EXPO_PUBLIC_API_URL) npm run export:web

verify-contract: migrate ## Confirm the committed TypeScript client matches FastAPI OpenAPI.
	@set -euo pipefail; \
	cleanup() { test -z "$${api_pid:-}" || kill "$$api_pid" 2>/dev/null || true; }; \
	trap cleanup EXIT INT TERM; \
	(cd $(API_DIR) && AI_PROVIDER_ORDER=fallback $(UVICORN) app.main:app --host 127.0.0.1 --port $(CONTRACT_PORT)) & api_pid=$$!; \
	for attempt in $$(seq 1 40); do \
		curl --silent --fail http://127.0.0.1:$(CONTRACT_PORT)/health/ready >/dev/null && break; \
		test "$$attempt" -lt 40 || (echo "API did not become ready" && exit 1); \
		sleep 0.25; \
	done; \
	cd $(MOBILE_DIR) && OPENAPI_URL=http://127.0.0.1:$(CONTRACT_PORT)/openapi.json npm run api:check

e2e: demo-reset ## Export the web build and run the seeded Playwright journey.
	cd $(MOBILE_DIR) && EXPO_PUBLIC_API_URL=$(EXPO_PUBLIC_API_URL) npm run export:web
	npm run e2e

e2e-api: demo-reset ## Internal: API process managed by Playwright.
	cd $(API_DIR) && AI_PROVIDER_ORDER=fallback $(UVICORN) app.main:app --host 127.0.0.1 --port $(API_PORT)

e2e-web: ## Internal: production Expo export managed by Playwright.
	npx serve --single $(MOBILE_DIR)/dist --listen tcp://127.0.0.1:4173 --no-clipboard

verify-container: ## Build the API image and prove its readiness health check.
	@if ! command -v docker >/dev/null 2>&1; then \
		echo "SKIP: Docker is unavailable; CI enforces the container readiness gate."; \
		exit 0; \
	fi; \
	set -euo pipefail; \
	cleanup() { API_PORT=$(CONTAINER_API_PORT) POSTGRES_PORT=$(CONTAINER_POSTGRES_PORT) docker compose down --volumes --remove-orphans >/dev/null 2>&1 || true; }; \
	trap cleanup EXIT INT TERM; \
	AI_PROVIDER_ORDER=fallback API_PORT=$(CONTAINER_API_PORT) POSTGRES_PORT=$(CONTAINER_POSTGRES_PORT) docker compose up --detach --build --wait db api; \
	curl --silent --show-error --fail http://127.0.0.1:$(CONTAINER_API_PORT)/health/ready >/dev/null; \
	echo "API container is ready"

clean: ## Remove generated local build and test output (not the database).
	rm -rf mobile/dist mobile/coverage playwright-report test-results
