.PHONY: help setup install run dev prod test clean docker logs stop

# Default target
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)CyberDuel Orchestrator - Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-15s$(NC) %s\n", $$1, $$2}'

setup: ## Initial setup (create venv, install deps)
	@echo "$(BLUE)🚀 Running setup...$(NC)"
	@chmod +x setup.sh
	@./setup.sh

install: ## Install/update dependencies
	@echo "$(BLUE)📦 Installing dependencies...$(NC)"
	@. venv/bin/activate && pip install -r requirements.txt

run: dev ## Alias for dev

dev: ## Run in development mode
	@echo "$(BLUE)🔧 Starting development server...$(NC)"
	@. venv/bin/activate && python app.py

prod: ## Run in production mode (Gunicorn)
	@echo "$(BLUE)🚀 Starting production server...$(NC)"
	@. venv/bin/activate && gunicorn -w 4 -b 0.0.0.0:5000 --timeout 300 app:app

test: ## Run tests with coverage
	@echo "$(BLUE)🧪 Running tests...$(NC)"
	@. venv/bin/activate && pytest tests/ -v --tb=short --cov=. --cov-report=html
	@echo "$(GREEN)Coverage report: htmlcov/index.html$(NC)"

docker-build: ## Build Docker image
	@echo "$(BLUE)🐳 Building Docker image...$(NC)"
	@docker build -t cyberduel-orchestrator:latest .

docker-run: ## Run with Docker
	@echo "$(BLUE)🐳 Starting Docker container...$(NC)"
	@docker run -d -p 5000:5000 --name cyberduel-orchestrator cyberduel-orchestrator:latest

docker-up: ## Start Docker Compose services
	@echo "$(BLUE)🐳 Starting services with Docker Compose...$(NC)"
	@docker-compose up -d

docker-down: ## Stop Docker Compose services
	@echo "$(YELLOW)🛑 Stopping Docker Compose services...$(NC)"
	@docker-compose down

docker-logs: ## View Docker logs
	@docker-compose logs -f

logs: ## View application logs
	@tail -f logs/orchestrator.log

logs-all: ## View all logs
	@tail -f logs/*.log

stop: ## Stop all running services
	@echo "$(YELLOW)🛑 Stopping services...$(NC)"
	@pkill -f "python app.py" || true
	@pkill -f "gunicorn.*app:app" || true
	@docker-compose down || true
	@echo "$(GREEN)✅ Services stopped$(NC)"

clean: ## Clean cache files and logs
	@echo "$(YELLOW)🧹 Cleaning...$(NC)"
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@rm -rf .pytest_cache
	@rm -rf htmlcov
	@rm -rf .coverage
	@rm -rf logs/*.log
	@echo "$(GREEN)✅ Cleaned$(NC)"

clean-all: clean ## Clean everything including venv
	@echo "$(RED)🗑️  Removing virtual environment...$(NC)"
	@rm -rf venv
	@echo "$(GREEN)✅ Deep clean complete$(NC)"

health: ## Check service health
	@echo "$(BLUE)🏥 Checking service health...$(NC)"
	@curl -s http://localhost:5000/api/health | python -m json.tool || echo "$(RED)❌ Service not responding$(NC)"

status: ## Show service status
	@echo "$(BLUE)📊 Service Status$(NC)"
	@echo ""
	@ps aux | grep -E "python app.py|gunicorn.*app:app" | grep -v grep || echo "$(YELLOW)No processes found$(NC)"
	@echo ""
	@echo "$(BLUE)Docker Containers:$(NC)"
	@docker ps --filter name=cyberduel || echo "$(YELLOW)No containers found$(NC)"

install-terraform: ## Install Terraform
	@echo "$(BLUE)📦 Installing Terraform...$(NC)"
	@chmod +x install_terraform.sh
	@./install_terraform.sh

format: ## Format code with black
	@echo "$(BLUE)🎨 Formatting code...$(NC)"
	@. venv/bin/activate && black . --line-length 100

lint: ## Run linter
	@echo "$(BLUE)🔍 Running linter...$(NC)"
	@. venv/bin/activate && flake8 . --max-line-length=100 --exclude=venv

check: test lint ## Run tests and linter

shell: ## Open Python shell with app context
	@. venv/bin/activate && python -i -c "from app import create_app; app = create_app(); ctx = app.app_context(); ctx.push(); print('App context loaded. Use `app` variable.')"

env: ## Show environment variables
	@echo "$(BLUE)🔐 Environment Configuration$(NC)"
	@cat .env | grep -v "^#" | grep -v "^$$"

backup: ## Backup configuration
	@echo "$(BLUE)💾 Creating backup...$(NC)"
	@mkdir -p backups
	@cp .env backups/.env.backup.$$(date +%Y%m%d_%H%M%S)
	@echo "$(GREEN)✅ Backup created$(NC)"

monitor: ## Monitor sessions in real-time
	@echo "$(BLUE)📊 Monitoring active sessions...$(NC)"
	@watch -n 2 'curl -s http://localhost:5000/api/sessions | python -m json.tool'

deps-update: ## Update all dependencies
	@echo "$(BLUE)⬆️  Updating dependencies...$(NC)"
	@. venv/bin/activate && pip list --outdated
	@. venv/bin/activate && pip install --upgrade -r requirements.txt

deps-freeze: ## Freeze current dependencies
	@echo "$(BLUE)❄️  Freezing dependencies...$(NC)"
	@. venv/bin/activate && pip freeze > requirements.txt
	@echo "$(GREEN)✅ requirements.txt updated$(NC)"