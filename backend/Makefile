.PHONY: help install run test clean migrate format lint docker-up docker-down

# Default target
help:
	@echo "I.E.M.S Backend - Available Commands:"
	@echo ""
	@echo "  make install       - Install dependencies and setup environment"
	@echo "  make run           - Run development server"
	@echo "  make test          - Run test suite"
	@echo "  make test-cov      - Run tests with coverage report"
	@echo "  make migrate       - Run database migrations"
	@echo "  make migrate-auto  - Auto-generate migration from models"
	@echo "  make format        - Format code with black"
	@echo "  make lint          - Lint code with flake8"
	@echo "  make clean         - Clean temporary files"
	@echo "  make docker-up     - Start Docker containers"
	@echo "  make docker-down   - Stop Docker containers"
	@echo "  make shell         - Open Python shell with app context"
	@echo "  make db-shell      - Open database shell"
	@echo ""

# Install dependencies
install:
	python3 -m venv venv
	. venv/bin/activate && pip install --upgrade pip
	. venv/bin/activate && pip install -r requirements.txt
	cp .env.example .env
	@echo "✓ Installation complete. Update .env with your credentials."

# Run development server
run:
	. venv/bin/activate && python app.py

# Run tests
test:
	. venv/bin/activate && pytest -v

# Run tests with coverage
test-cov:
	. venv/bin/activate && pytest --cov=. --cov-report=html --cov-report=term -v
	@echo "Coverage report generated in htmlcov/index.html"

# Database migrations
migrate:
	. venv/bin/activate && alembic upgrade head

migrate-auto:
	. venv/bin/activate && alembic revision --autogenerate -m "$(msg)"
	@echo "Migration created. Review it in alembic/versions/ before applying."

migrate-rollback:
	. venv/bin/activate && alembic downgrade -1

# Code formatting
format:
	. venv/bin/activate && black .
	@echo "✓ Code formatted with black"

# Linting
lint:
	. venv/bin/activate && flake8 . --count --statistics
	@echo "✓ Linting complete"

# Type checking
typecheck:
	. venv/bin/activate && mypy .

# Security check
security:
	. venv/bin/activate && bandit -r . -f screen
	. venv/bin/activate && safety check

# Clean temporary files
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.log" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf dist
	rm -rf build
	rm -rf *.egg-info
	@echo "✓ Cleaned temporary files"

# Docker commands
docker-up:
	docker-compose up -d
	@echo "✓ Docker containers started"

docker-down:
	docker-compose down
	@echo "✓ Docker containers stopped"

docker-logs:
	docker-compose logs -f backend

docker-rebuild:
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d

# Python shell with app context
shell:
	. venv/bin/activate && python -c "from app import create_app; app = create_app(); app.app_context().push(); import code; code.interact(local=locals())"

# Database shell
db-shell:
	@if [ -f .env ]; then \
		. .env && psql $$DATABASE_URL; \
	else \
		echo "Error: .env file not found"; \
	fi

# Create superadmin user
create-admin:
	. venv/bin/activate && python -c "\
from app import create_app; \
from models import User, UserRole; \
from utils.auth import AuthUtils; \
import uuid; \
app = create_app(); \
with app.app_context(): \
    email = input('Admin email: '); \
    password = input('Admin password: '); \
    name = input('Admin name: '); \
    admin = User( \
        id=uuid.uuid4(), \
        email=email, \
        password_hash=AuthUtils.hash_password(password), \
        role=UserRole.SUPERADMIN, \
        name=name, \
        email_verified=True \
    ); \
    app.db_session.add(admin); \
    app.db_session.commit(); \
    print(f'✓ Superadmin created: {email}'); \
"

# Backup database
backup-db:
	@if [ -f .env ]; then \
		. .env && pg_dump $$DATABASE_URL > backup_$$(date +%Y%m%d_%H%M%S).sql; \
		echo "✓ Database backup created"; \
	else \
		echo "Error: .env file not found"; \
	fi

# Generate requirements.txt from environment
freeze:
	. venv/bin/activate && pip freeze > requirements.txt
	@echo "✓ requirements.txt updated"

# Check for outdated packages
outdated:
	. venv/bin/activate && pip list --outdated

# Update all packages (use with caution)
update-deps:
	. venv/bin/activate && pip list --outdated --format=freeze | grep -v '^\-e' | cut -d = -f 1 | xargs -n1 pip install -U
	@echo "✓ Dependencies updated"

# Production deployment preparation
prod-check:
	@echo "Running production readiness checks..."
	@echo "1. Checking environment variables..."
	@grep -q "FLASK_ENV=production" .env && echo "✓ FLASK_ENV is production" || echo "✗ FLASK_ENV should be production"
	@grep -q "DEBUG=False" .env && echo "✓ DEBUG is False" || echo "✗ DEBUG should be False"
	@echo "2. Running security checks..."
	@make security
	@echo "3. Running tests..."
	@make test
	@echo "✓ Production checks complete"