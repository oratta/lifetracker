# Worklog App Build Makefile

.PHONY: all build clean deploy run dev

# Default target
all: build

# Build the application
build:
	@echo "Building Worklog.app..."
	pyinstaller Worklog.spec --noconfirm
	@echo "Build complete: dist/Worklog.app"

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	rm -rf build dist __pycache__ *.pyc
	rm -rf ui/__pycache__
	@echo "Clean complete"

# Deploy to /Applications
deploy: build
	@echo "Deploying to /Applications..."
	./deploy.sh
	@echo "Deploy complete"

# Run the app in development mode
dev:
	@echo "Starting in development mode..."
	python app.py

# Run the built app
run:
	@echo "Starting Worklog.app..."
	open dist/Worklog.app

# Quick rebuild and run
rebuild: clean build run

# Show help
help:
	@echo "Worklog Build Commands:"
	@echo "  make build   - Build Worklog.app"
	@echo "  make clean   - Clean build artifacts"
	@echo "  make deploy  - Build and deploy to /Applications"
	@echo "  make dev     - Run in development mode"
	@echo "  make run     - Run the built app"
	@echo "  make rebuild - Clean, build, and run"
