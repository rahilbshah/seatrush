.PHONY: up down migrate logs test lint help

help:
	@echo "Available commands:"
	@echo "  make up     - Start the application using Docker Compose"
	@echo "  make down   - Stop the application using Docker Compose"
	@echo "  make migrate - Run database migrations"
	@echo "  make logs   - View logs of the backend service"
	@echo "  make test   - Run tests"
	@echo "  make lint   - Run linters and format code"
	@echo "  make help   - Show this help message"

up:
	docker compose up -d

down:
	docker compose down

migrate:
	cd backend && docker compose exec backend alembic upgrade head

logs:
	docker compose logs -f backend

test:
	cd backend && uv run pytest

lint:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run lint-imports

