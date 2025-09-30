.PHONY: help install dev-install test lint format clean build docs serve

# Default target
help:
	@echo "MultiAgent-Flow Development Commands"
	@echo "=================================="
	@echo "install      - Install production dependencies"
	@echo "dev-install  - Install development dependencies"
	@echo "test         - Run all tests"
	@echo "lint         - Run linting checks"
	@echo "format       - Format code with black and isort"
	@echo "clean        - Clean build artifacts"
	@echo "build        - Build the package"
	@echo "docs         - Build documentation"
	@echo "serve        - Start development server"

# Installation
install:
	pip install -e .

dev-install:
	pip install -e ".[dev,baidu,web]"
	pre-commit install

# Testing
test:
	pytest tests/ -v --cov=multiagent --cov-report=html --cov-report=term

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

test-performance:
	pytest tests/performance/ -v

# Code quality
lint:
	black --check multiagent/ tests/ examples/
	isort --check-only multiagent/ tests/ examples/
	mypy multiagent/

format:
	black multiagent/ tests/ examples/
	isort multiagent/ tests/ examples/

# Cleanup
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Build
build: clean
	python -m build

# Documentation
docs:
	@echo "Building documentation..."
	@echo "Documentation will be available in docs/"

# Development server
serve:
	python scripts/run.py --mode interactive