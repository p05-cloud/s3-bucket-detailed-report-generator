#!/bin/bash
#===============================================================================
# S3 Bucket Report Generator - Manual Invoke Script
#===============================================================================
# Usage: ./scripts/invoke.sh [stack-name]
# Example: ./scripts/invoke.sh s3-report-dev
#===============================================================================

set -euo pipefail

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }

STACK_NAME=${1:-"s3-report-dev"}

log_info "Invoking Lambda function from stack: ${STACK_NAME}"

# Get function name from stack
FUNCTION_NAME=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --query 'Stacks[0].Outputs[?OutputKey==`FunctionName`].OutputValue' \
    --output text)

if [ -z "$FUNCTION_NAME" ]; then
    echo "Error: Could not find function name from stack $STACK_NAME"
    exit 1
fi

log_info "Function: ${FUNCTION_NAME}"
log_info "Starting invocation (this may take several minutes for large accounts)..."

# Invoke the function
aws lambda invoke \
    --function-name "$FUNCTION_NAME" \
    --payload '{}' \
    --cli-read-timeout 600 \
    /tmp/response.json

log_success "Invocation complete!"
echo ""
echo "Response:"
cat /tmp/response.json | jq .
echo ""

# Get report location
REPORT_LOCATION=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --query 'Stacks[0].Outputs[?OutputKey==`ReportLocation`].OutputValue' \
    --output text)

log_info "Check your report at: ${REPORT_LOCATION}"
log_info "Check your email for the notification with download link"
