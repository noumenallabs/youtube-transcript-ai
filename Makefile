.PHONY: test test-unit test-integration test-cov test-fast clean help install-test

# Default target
help:
	@echo "YouTube Transcript AI - Test Commands"
	@echo ""
	@echo "Available targets:"
	@echo "  make install-test    Install test dependencies"
	@echo "  make test           Run all tests"
	@echo "  make test-unit      Run unit tests only"
	@echo "  make test-integration Run integration tests only"
	@echo "  make test-cov       Run tests with coverage report"
	@echo "  make test-fast      Run tests without slow tests"
	@echo "  make test-watch     Run tests in watch mode"
	@echo "  make clean          Clean test artifacts"
	@echo "  make lint           Run linting checks"
	@echo "  make format         Format code with black"

# Install test dependencies
install-test:
	pip install -r requirements-test.txt

# Run all tests
test:
	pytest -v

# Run unit tests only
test-unit:
	pytest -v -m "not integration"

# Run integration tests only
test-integration:
	pytest -v -m integration

# Run tests with coverage
test-cov:
	pytest --cov=app --cov=config --cov-report=term-missing --cov-report=html

# Run tests without slow tests
test-fast:
	pytest -v -m "not slow"

# Run tests in watch mode (requires pytest-watch)
test-watch:
	pytest-watch

# Run specific test file
test-file:
	@echo "Usage: make test-file FILE=tests/test_models.py"
	pytest -v $(FILE)

# Run tests with specific marker
test-marker:
	@echo "Usage: make test-marker MARKER=unit"
	pytest -v -m $(MARKER)

# Clean test artifacts
clean:
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf **/__pycache__
	rm -rf **/*.pyc
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Run linting
lint:
	ruff check .
	mypy app

# Format code
format:
	black app tests
	ruff check --fix .

# Run tests and open coverage report
test-coverage-html: test-cov
	open htmlcov/index.html

# Quick test run (fast tests with minimal output)
test-quick:
	pytest -q -m "not slow and not integration"

# Verbose test run with debugging
test-debug:
	pytest -vv --tb=long --log-cli-level=DEBUG

# Run tests in parallel (requires pytest-xdist)
test-parallel:
	pytest -n auto

# Generate test report
test-report:
	pytest --html=report.html --self-contained-html

# Check test coverage threshold
test-coverage-check:
	pytest --cov=app --cov=config --cov-report=term --cov-fail-under=80
