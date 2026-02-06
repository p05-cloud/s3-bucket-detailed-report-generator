#!/bin/bash
#===============================================================================
# S3 Bucket Report Generator - Cleanup Script
#===============================================================================
# Usage: ./scripts/cleanup.sh <stack-name> [--force]
# Example: ./scripts/cleanup.sh s3-report-dev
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
    echo "Usage: $0 <stack-name> [--force]"
    echo ""
    echo "Arguments:"
    echo "  stack-name   CloudFormation stack name to delete"
    echo "  --force      Skip confirmation prompt"
    echo ""
    echo "Note: The report S3 bucket is retained (not deleted) to preserve reports."
    exit 1
}

# Check arguments
if [ $# -lt 1 ]; then
    usage
fi

STACK_NAME=$1
FORCE=${2:-""}

# Check if stack exists
if ! aws cloudformation describe-stacks --stack-name "$STACK_NAME" &>/dev/null; then
    log_warning "Stack does not exist: ${STACK_NAME}"
    exit 0
fi

log_info "=========================================="
log_info "Stack Deletion"
log_info "=========================================="
log_info "Stack Name: ${STACK_NAME}"
log_info "=========================================="

# Get report bucket name
REPORT_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name "$STACK_NAME" \
    --query 'Stacks[0].Outputs[?OutputKey==`ReportBucketName`].OutputValue' \
    --output text 2>/dev/null || echo "")

if [ -n "$REPORT_BUCKET" ]; then
    log_warning "Note: Report bucket '${REPORT_BUCKET}' will be RETAINED (not deleted)"
    log_warning "You can manually delete it later if needed"
fi

# Confirmation
if [ "$FORCE" != "--force" ]; then
    echo ""
    log_warning "This will delete the stack and its resources (except the S3 bucket)!"
    read -p "Are you sure you want to delete stack '${STACK_NAME}'? (yes/no): " CONFIRM
    
    if [ "$CONFIRM" != "yes" ]; then
        log_info "Deletion cancelled"
        exit 0
    fi
fi

# Delete the stack
log_info "Deleting stack: ${STACK_NAME}"
aws cloudformation delete-stack --stack-name "$STACK_NAME"

log_info "Waiting for deletion to complete..."
aws cloudformation wait stack-delete-complete --stack-name "$STACK_NAME"

log_success "Stack deleted successfully!"

if [ -n "$REPORT_BUCKET" ]; then
    log_info ""
    log_info "To delete the retained report bucket (if desired):"
    log_info "  aws s3 rb s3://${REPORT_BUCKET} --force"
fi
