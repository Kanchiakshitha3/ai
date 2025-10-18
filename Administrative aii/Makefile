# Makefile for Educator Administrative Assistant

.PHONY: help install test test-unit test-integration test-coverage lint format clean setup-dev run docker-build docker-run

# Default target
help:
	@echo "Educator Administrative Assistant - Available Commands:"
	@echo "=================================================="
	@echo "Development:"
	@echo "  setup-dev      Set up development environment"
	@echo "  install        Install dependencies"
	@echo "  run            Run the application in development mode"
	@echo ""
	@echo "Testing:"
	@echo "  test           Run all tests"
	@echo "  test-unit      Run unit tests only"
	@echo "  test-integration Run integration tests only"
	@echo "  test-coverage  Run tests with coverage report"
	@echo ""
	@echo "Code Quality:"
	@echo "  lint           Run linting (flake8)"
	@echo "  format         Format code with black"
	@echo "  clean          Clean up temporary files"
	@echo ""
	@echo "Docker:"
	@echo "  docker-build   Build Docker image"
	@echo "  docker-run     Run with Docker Compose"
	@echo "  docker-stop    Stop Docker Compose services"

# Development setup
setup-dev:
	@echo "🚀 Setting up development environment..."
	python scripts/setup_dev.py

install:
	@echo "📦 Installing dependencies..."
	pip install -r requirements.txt

run:
	@echo "🏃 Running application in development mode..."
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Testing
test:
	@echo "🧪 Running all tests..."
	pytest tests/ -v

test-unit:
	@echo "🧪 Running unit tests..."
	pytest tests/ -v -m unit

test-integration:
	@echo "🧪 Running integration tests..."
	pytest tests/ -v -m integration

test-coverage:
	@echo "🧪 Running tests with coverage..."
	pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing

# Code quality
lint:
	@echo "🔍 Running linting..."
	flake8 app/ tests/ --max-line-length=100 --exclude=__pycache__

format:
	@echo "✨ Formatting code..."
	black app/ tests/ --line-length=100

# Cleanup
clean:
	@echo "🧹 Cleaning up temporary files..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

# Docker
docker-build:
	@echo "🐳 Building Docker image..."
	docker build -t educator-admin-assistant .

docker-run:
	@echo "🐳 Running with Docker Compose..."
	docker-compose up -d

docker-stop:
	@echo "🐳 Stopping Docker Compose services..."
	docker-compose down

docker-logs:
	@echo "🐳 Viewing Docker logs..."
	docker-compose logs -f

# Database
db-create:
	@echo "🗄️ Creating database tables..."
	python -c "from app.models.database import Base, engine; Base.metadata.create_all(bind=engine)"

db-reset:
	@echo "🗄️ Resetting database..."
	python -c "from app.models.database import Base, engine; Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)"

# Security
security-check:
	@echo "🔒 Running security checks..."
	safety check
	bandit -r app/

# Documentation
docs-serve:
	@echo "📚 Serving documentation..."
	mkdocs serve

docs-build:
	@echo "📚 Building documentation..."
	mkdocs build

# Production deployment
deploy-staging:
	@echo "🚀 Deploying to staging..."
	@echo "This would deploy to staging environment"

deploy-production:
	@echo "🚀 Deploying to production..."
	@echo "This would deploy to production environment"

# All-in-one commands
ci: clean install lint test
	@echo "✅ CI pipeline completed successfully"

dev-setup: clean install setup-dev
	@echo "✅ Development environment ready"
