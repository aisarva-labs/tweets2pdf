#!/bin/bash
# One-command deployment script for tweets2pdf
# Usage: ./deploy-local.sh [init|plan|apply|deploy|destroy]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TERRAFORM_DIR="$SCRIPT_DIR/terraform"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log() { echo -e "${GREEN}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."

    if ! command -v terraform &> /dev/null; then
        error "Terraform is not installed. Install it from https://terraform.io"
    fi

    if ! command -v aws &> /dev/null; then
        error "AWS CLI is not installed. Install it from https://aws.amazon.com/cli/"
    fi

    # Check AWS credentials
    if ! aws sts get-caller-identity --profile twitterconvert &> /dev/null; then
        error "AWS credentials not configured. Run: aws configure --profile twitterconvert"
    fi

    log "Prerequisites check passed!"
}

# Initialize Terraform
init() {
    log "Initializing Terraform..."
    cd "$TERRAFORM_DIR"
    terraform init
    log "Terraform initialized!"
}

# Plan infrastructure changes
plan() {
    log "Planning infrastructure changes..."
    cd "$TERRAFORM_DIR"

    # Copy example tfvars if not exists
    if [ ! -f terraform.tfvars ]; then
        cp terraform.tfvars.example terraform.tfvars
        warn "Created terraform.tfvars from example. Edit it if needed."
    fi

    terraform plan -out=tfplan
    log "Plan complete! Review the changes above."
}

# Apply infrastructure changes
apply() {
    log "Applying infrastructure changes..."
    cd "$TERRAFORM_DIR"

    if [ ! -f tfplan ]; then
        warn "No plan file found. Running plan first..."
        plan
    fi

    terraform apply tfplan
    rm -f tfplan

    log "Infrastructure created!"
    echo ""
    terraform output
}

# Deploy application to EC2
deploy_app() {
    log "Deploying application..."
    cd "$TERRAFORM_DIR"

    chmod +x deploy.sh
    ./deploy.sh
}

# Full deployment (init + apply + deploy)
full_deploy() {
    check_prerequisites
    init
    plan
    apply
    deploy_app
}

# Destroy infrastructure
destroy() {
    warn "This will DESTROY all infrastructure!"
    read -p "Are you sure? (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        log "Aborted."
        exit 0
    fi

    cd "$TERRAFORM_DIR"
    terraform destroy
    log "Infrastructure destroyed."
}

# Show status
status() {
    cd "$TERRAFORM_DIR"
    if terraform output &> /dev/null; then
        echo ""
        echo "=========================================="
        echo "tweets2pdf Deployment Status"
        echo "=========================================="
        terraform output
    else
        warn "No deployment found. Run './deploy-local.sh full' to deploy."
    fi
}

# SSH into instance
ssh_connect() {
    cd "$TERRAFORM_DIR"
    SSH_CMD=$(terraform output -raw ssh_command 2>/dev/null || echo "")
    if [ -z "$SSH_CMD" ]; then
        error "No instance found. Deploy first."
    fi
    log "Connecting to instance..."
    eval "$SSH_CMD"
}

# Show help
show_help() {
    echo "tweets2pdf Deployment Script"
    echo ""
    echo "Usage: ./deploy-local.sh [command]"
    echo ""
    echo "Commands:"
    echo "  full      Full deployment (init + apply + deploy)"
    echo "  init      Initialize Terraform"
    echo "  plan      Plan infrastructure changes"
    echo "  apply     Apply infrastructure changes"
    echo "  deploy    Deploy application to EC2"
    echo "  status    Show deployment status"
    echo "  ssh       SSH into the EC2 instance"
    echo "  destroy   Destroy all infrastructure"
    echo "  help      Show this help message"
    echo ""
    echo "Quick start:"
    echo "  ./deploy-local.sh full"
    echo ""
}

# Main
case "${1:-help}" in
    full)
        full_deploy
        ;;
    init)
        init
        ;;
    plan)
        plan
        ;;
    apply)
        apply
        ;;
    deploy)
        deploy_app
        ;;
    status)
        status
        ;;
    ssh)
        ssh_connect
        ;;
    destroy)
        destroy
        ;;
    help|*)
        show_help
        ;;
esac
