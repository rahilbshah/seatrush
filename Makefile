.PHONY: format up down migrate logs web test test-backend test-frontend lint lint-backend lint-frontend loadtest help

help:
	@echo "Available commands:"
	@echo "  make up     - Start the application using Docker Compose"
	@echo "  make down   - Stop the application using Docker Compose"
	@echo "  make migrate - Run database migrations"
	@echo "  make logs   - View logs of the backend service"
	@echo "  make web    - Start the frontend on http://localhost:5173"
	@echo "  make test   - Run backend and frontend tests"
	@echo "  make format - Format backend and frontend code"
	@echo "  make lint   - Run linters and format code"
	@echo "  make loadtest SCENARIO=contention - Run a k6 scenario, then count oversold seats"
	@echo "  make help   - Show this help message"

up:
	docker compose up -d

down:
	docker compose down

migrate:
	cd backend && docker compose exec backend alembic upgrade head

logs:
	docker compose logs -f backend

web:
	cd frontend && npm run dev

test: test-backend test-frontend

test-backend:
	cd backend && uv run pytest

test-frontend:
	cd frontend && npm test

format:
	cd backend && uv run ruff format .
	cd frontend && npm run format

lint: lint-backend lint-frontend

lint-backend:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run lint-imports

lint-frontend:
	cd frontend && npm run format:check && npm run lint && npm run typecheck

SCENARIO ?= contention

# The leading "-" goes on to the count even when k6 reports a failure.
loadtest:
	-k6 run loadtest/$(SCENARIO).js
	docker compose exec -T postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"' < loadtest/oversold.sql
