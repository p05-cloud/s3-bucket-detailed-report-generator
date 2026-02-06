#===============================================================================
# S3 Bucket Detailed Report Generator - Makefile
#===============================================================================
# Usage: make <target> [ENV=<environment>] [STACK_NAME=<name>]
#===============================================================================

.PHONY: help init validate build deploy invoke delete clean test lint

# Default values
ENV ?= dev
STACK_NAME ?= s3-report-$(ENV)

# Colors
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m

#---------------------------------------
# Help
#---------------------------------------
help: ## Show this help message
	@echo ""
	@echo "$(BLUE)S3 Bucket Detailed Report Generator$(NC)"
	@echo ""
	@echo "$(GREEN)Usage:$(NC)"
	@echo "  make <target> [ENV=dev|prod] [STACK_NAME=name]"
	@echo ""
	@echo "$(GREEN)Targets:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(BLUE)%-15s$(NC) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(GREEN)Examples:$(NC)"
	@echo "  make init                    # Install dependencies"
	@echo "  make validate                # Validate SAM template"
	@echo "  make build                   # Build the application"
	@echo "  make deploy ENV=dev          # Deploy to dev environment"
	@echo "  make invoke ENV=dev          # Manually trigger report generation"
	@echo "  make delete STACK_NAME=xyz   # Delete stack"
	@echo ""

#---------------------------------------
# Setup
#---------------------------------------
init: ## Initialize development environment
	@echo "$(BLUE)Installing dependencies...$(NC)"
	@pip install -r requirements.txt
	@chmod +x scripts/*.sh
	@echo "$(GREEN)Done! Make sure SAM CLI is installed.$(NC)"

#---------------------------------------
# Validation & Build
#---------------------------------------
validate: ## Validate SAM template
	@echo "$(BLUE)Validating SAM template...$(NC)"
	@sam validate --lint
	@echo "$(GREEN)Validation passed!$(NC)"

build: validate ## Build SAM application
	@echo "$(BLUE)Building SAM application...$(NC)"
	@sam build --use-container
	@echo "$(GREEN)Build complete!$(NC)"

#---------------------------------------
# Deployment
#---------------------------------------
deploy: build ## Deploy to specified environment
	@echo "$(BLUE)Deploying to $(ENV)...$(NC)"
	@./scripts/deploy.sh $(ENV) $(STACK_NAME)

deploy-dev: ## Deploy to dev environment
	@$(MAKE) deploy ENV=dev

deploy-prod: ## Deploy to prod (with confirmation)
	@echo "$(YELLOW)WARNING: Deploying to PRODUCTION$(NC)"
	@read -p "Are you sure? (yes/no): " c && [ "$$c" = "yes" ]
	@$(MAKE) deploy ENV=prod

#---------------------------------------
# Invocation
#---------------------------------------
invoke: ## Manually invoke the Lambda function
	@echo "$(BLUE)Invoking function for $(STACK_NAME)...$(NC)"
	@./scripts/invoke.sh $(STACK_NAME)

invoke-dev: ## Invoke dev function
	@$(MAKE) invoke STACK_NAME=s3-report-dev

invoke-prod: ## Invoke prod function
	@$(MAKE) invoke STACK_NAME=s3-report-prod

#---------------------------------------
# Cleanup
#---------------------------------------
delete: ## Delete the stack
	@echo "$(BLUE)Deleting stack $(STACK_NAME)...$(NC)"
	@./scripts/cleanup.sh $(STACK_NAME)

delete-force: ## Delete stack without confirmation
	@./scripts/cleanup.sh $(STACK_NAME) --force

#---------------------------------------
# Testing & Linting
#---------------------------------------
test: ## Run unit tests
	@echo "$(BLUE)Running tests...$(NC)"
	@pytest tests/ -v --cov=src/

lint: ## Run linting
	@echo "$(BLUE)Running linting...$(NC)"
	@flake8 src/ --max-line-length=120
	@black src/ --check

format: ## Format code with black
	@black src/

#---------------------------------------
# Utilities
#---------------------------------------
clean: ## Clean build artifacts
	@echo "$(BLUE)Cleaning build artifacts...$(NC)"
	@rm -rf .aws-sam/
	@rm -rf __pycache__/
	@rm -rf src/__pycache__/
	@rm -rf .pytest_cache/
	@rm -rf htmlcov/
	@rm -f .coverage
	@echo "$(GREEN)Cleaned!$(NC)"

logs: ## Tail Lambda logs
	@echo "$(BLUE)Tailing logs for $(STACK_NAME)...$(NC)"
	@sam logs --stack-name $(STACK_NAME) --tail

status: ## Show stack status
	@echo "$(BLUE)Stack Status: $(STACK_NAME)$(NC)"
	@aws cloudformation describe-stacks --stack-name $(STACK_NAME) \
		--query 'Stacks[0].{Status:StackStatus,Created:CreationTime}' \
		--output table 2>/dev/null || echo "Stack not found"

outputs: ## Show stack outputs
	@echo "$(BLUE)Stack Outputs: $(STACK_NAME)$(NC)"
	@aws cloudformation describe-stacks --stack-name $(STACK_NAME) \
		--query 'Stacks[0].Outputs[*].[OutputKey,OutputValue]' \
		--output table 2>/dev/null || echo "Stack not found"
