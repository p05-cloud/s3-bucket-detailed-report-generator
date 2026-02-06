#!/bin/bash
#===============================================================================
# S3 Bucket Report Generator - Deploy Script
#===============================================================================
# Usage: ./scripts/deploy.sh <environment> [stack-name]
# Example: ./scripts/deploy.sh dev
#===============================================================================

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

usage() {
    echo "Usage: $0 <environment> [stack-name]"
    echo ""
    echo "Arguments:"
    echo "  environment   Environment name (dev, prod)"
    echo "  stack-name    Optional: CloudFormation stack name (default: s3-report-<env>)"
    echo ""
    echo "Examples:"
    echo "  $0 dev"
    echo "  $0 prod my-s3-report-stack"
    exit 1
}

# Check arguments
if [ $# -lt 1 ]; then
    usage
fi

ENV=$1
STACK_NAME=${2:-"s3-report-${ENV}"}

# Validate environment
if [[ ! "$ENV" =~ ^(dev|prod)$ ]]; then
    log_error "Invalid environment: $ENV"
    log_error "Valid environments: dev, prod"
    exit 1
fi

# Set paths
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PARAMS_FILE="${PROJECT_ROOT}/parameters/${ENV}.json"

# Check if SAM CLI is installed
if ! command -v sam &> /dev/null; then
    log_error "SAM CLI is not installed. Install it from: https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html"
    exit 1
fi

# Check if params file exists
if [ ! -f "$PARAMS_FILE" ]; then
    log_error "Parameters file not found: $PARAMS_FILE"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &>/dev/null; then
    log_error "AWS credentials not configured or invalid"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region || echo "us-east-1")

log_info "=========================================="
log_info "S3 Bucket Report Generator Deployment"
log_info "=========================================="
log_info "Environment: ${ENV}"
log_info "Stack Name:  ${STACK_NAME}"
log_info "Account:     ${ACCOUNT_ID}"
log_info "Region:      ${REGION}"
log_info "=========================================="

# Extract parameters from JSON
PARAMS=$(jq -r '.Parameters | to_entries | map("\(.key)=\(.value)") | join(" ")' "$PARAMS_FILE")
TAGS=$(jq -r '.Tags | to_entries | map("\(.key)=\(.value)") | join(" ")' "$PARAMS_FILE")

# Change to project root
cd "$PROJECT_ROOT"

# Validate template
log_info "Validating SAM template..."
sam validate --lint
log_success "Template validation passed"

# Build the application
log_info "Building SAM application..."
sam build --use-container
log_success "Build completed"

# Deploy
log_info "Deploying stack..."
sam deploy \
    --stack-name "$STACK_NAME" \
    --parameter-overrides $PARAMS \
    --tags $TAGS \
    --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM \
    --resolve-s3 \
    --no-confirm-changeset \
    --no-fail-on-empty-changeset

log_success "=========================================="
log_success "Deployment Complete!"
log_success "=========================================="

# Show outputs
log_info "Stack Outputs:"
aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --query 'Stacks[0].Outputs[*].[OutputKey, OutputValue]' \
    --output table

log_info ""
log_info "To manually invoke the function:"
aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --query 'Stacks[0].Outputs[?OutputKey==`InvokeCommand`].OutputValue' \
    --output text
