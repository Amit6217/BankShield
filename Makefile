# BankShield Makefile
# Common commands for development workflow

PYTHON = python
PIP = pip
PROJECT_DIR = .

.PHONY: help install setup venv clean test lint run-api run-dashboard pipeline train docker-up docker-down

help: ## Show this help message
	@echo BankShield - Available commands:
	@echo.
	@echo   make install        Install all dependencies
	@echo   make setup          Full project setup (install + db init)
	@echo   make test           Run all tests
	@echo   make lint           Run code linter
	@echo   make pipeline       Run ETL pipeline
	@echo   make train          Train ML models
	@echo   make run-api        Start FastAPI server
	@echo   make run-dashboard  Start Streamlit dashboard
	@echo   make docker-up      Start all services with Docker
	@echo   make docker-down    Stop Docker services
	@echo   make sample-data    Generate sample data for development
	@echo   make clean          Remove generated files

install: ## Install all dependencies
	$(PIP) install -r requirements.txt

setup: install ## Full setup: install deps and initialize database
	$(PYTHON) -c "from backend.app.database import init_db; init_db()"
	@echo Database initialized successfully.

test: ## Run all tests
	$(PYTHON) -m pytest tests/ -v --tb=short

lint: ## Run linter
	$(PYTHON) -m ruff check .

pipeline: ## Run ETL pipeline
	$(PYTHON) scripts/run_pipeline.py

train: ## Train ML models
	$(PYTHON) scripts/train_model.py

run-api: ## Start FastAPI backend
	$(PYTHON) -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

run-dashboard: ## Start Streamlit dashboard
	$(PYTHON) -m streamlit run dashboard/app.py --server.port 8501

sample-data: ## Generate sample data for development
	$(PYTHON) scripts/generate_sample_data.py

docker-up: ## Start all services with Docker Compose
	docker compose up -d --build

docker-down: ## Stop Docker Compose services
	docker compose down

clean: ## Remove generated files
	del /s /q *.pyc 2>nul
	rmdir /s /q __pycache__ 2>nul
	rmdir /s /q .pytest_cache 2>nul
	rmdir /s /q htmlcov 2>nul
	del bankshield.db 2>nul
