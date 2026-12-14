.PHONY: dev dev-up dev-down seed test test-backend test-frontend lint clean help

help:
	@echo "LoanVerify RAG - Command Center"
	@echo "==============================="
	@echo "make dev          - Run standalone development mode (FastAPI + Vite)"
	@echo "make dev-docker   - Run full stack in Docker Compose"
	@echo "make seed         - Seed test users, companies, KB policies, synthetic PDFs"
	@echo "make test         - Run all backend and frontend tests"
	@echo "make test-backend - Run pytest test suite"
	@echo "make test-frontend- Run vitest test suite"
	@echo "make lint         - Run linting and type checks"
	@echo "make clean        - Clean temporary files and test caches"

dev:
	@echo "Starting LoanVerify RAG standalone local development..."
	python apps/api/app/seed/seed_data.py
	powershell -Command "Start-Process python -ArgumentList '-m', 'uvicorn', 'app.main:app', '--reload', '--port', '8000' -WorkingDirectory 'apps/api'; cd apps/web; npm run dev"

dev-docker:
	docker-compose -f infra/docker-compose.yml up --build

dev-down:
	docker-compose -f infra/docker-compose.yml down -v

seed:
	python apps/api/app/seed/seed_data.py

test: test-backend test-frontend

test-backend:
	cd apps/api && python -m pytest tests/ -v

test-frontend:
	cd apps/web && npm test -- --run

lint:
	cd apps/api && python -m pytest --version
	cd apps/web && npm run build
