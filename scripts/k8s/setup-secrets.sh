#!/bin/bash
# =============================================================================
# CreatorVault - Kubernetes Secret Setup Script
# =============================================================================
# Purpose: Create Kubernetes secrets from environment variables or .env file
# Usage: ./scripts/k8s/setup-secrets.sh [namespace]
# =============================================================================

set -e  # Exit on error
set -u  # Exit on undefined variable

# Configuration
DEFAULT_NAMESPACE="creatorvault"
NAMESPACE="${1:-$DEFAULT_NAMESPACE}"
ENV_FILE="${2:-.env}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# Check if kubectl is available
if ! command -v kubectl &> /dev/null; then
    log_error "kubectl is not installed. Please install kubectl and try again."
    exit 1
fi

# Check if namespace exists
if ! kubectl get namespace "$NAMESPACE" &> /dev/null; then
    log_warn "Namespace '$NAMESPACE' does not exist."
    read -p "Create namespace? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        kubectl create namespace "$NAMESPACE"
        log_info "Namespace '$NAMESPACE' created."
    else
        log_error "Cannot proceed without namespace."
        exit 1
    fi
fi

log_info "Setting up secrets for namespace: $NAMESPACE"

# Function to read value from .env file or prompt user
get_secret_value() {
    local var_name=$1
    local description=$2
    local default_value=${3:-}

    # Try to read from .env file first
    if [ -f "$ENV_FILE" ]; then
        local value=$(grep "^${var_name}=" "$ENV_FILE" | cut -d '=' -f2- | tr -d '"' | tr -d "'")
        if [ -n "$value" ]; then
            echo "$value"
            return
        fi
    fi

    # Prompt user if not found in .env
    if [ -n "$default_value" ]; then
        read -p "$description [$default_value]: " value
        echo "${value:-$default_value}"
    else
        read -p "$description (required): " value
        while [ -z "$value" ]; do
            log_warn "This value is required."
            read -p "$description: " value
        done
        echo "$value"
    fi
}

# Backend secrets
log_step "Configuring backend secrets..."

DATABASE_URL=$(get_secret_value "DATABASE_URL" "Database URL (postgresql+psycopg://...)")
BETTER_AUTH_SECRET=$(get_secret_value "BETTER_AUTH_SECRET" "Better Auth Secret")
OPENAI_API_KEY=$(get_secret_value "OPENAI_API_KEY" "OpenAI API Key (optional)" "")
OPENROUTER_API_KEY=$(get_secret_value "OPENROUTER_API_KEY" "OpenRouter API Key (optional)" "")
QWEN_REFRESH_TOKEN=$(get_secret_value "QWEN_REFRESH_TOKEN" "Qwen Refresh Token (optional)" "")

# Create backend secret
log_info "Creating backend secret..."
kubectl create secret generic creatorvault-backend-secret \
    --namespace="$NAMESPACE" \
    --from-literal=database-url="$DATABASE_URL" \
    --from-literal=better-auth-secret="$BETTER_AUTH_SECRET" \
    --from-literal=openai-api-key="$OPENAI_API_KEY" \
    --from-literal=openrouter-api-key="$OPENROUTER_API_KEY" \
    --from-literal=qwen-refresh-token="$QWEN_REFRESH_TOKEN" \
    --dry-run=client -o yaml | kubectl apply -f -

log_info "✓ Backend secret created/updated"

# Frontend secrets (if needed - typically shares BETTER_AUTH_SECRET with backend)
log_step "Configuring frontend secrets..."
log_info "Frontend will use the same BETTER_AUTH_SECRET as backend"

# Verify secrets were created
log_step "Verifying secrets..."
if kubectl get secret creatorvault-backend-secret -n "$NAMESPACE" &> /dev/null; then
    log_info "✓ Backend secret exists"
else
    log_error "✗ Backend secret not found"
    exit 1
fi

log_info "Secret setup complete!"
log_warn "IMPORTANT: Never commit secrets to version control"
log_info "For production, use external secret management (Sealed Secrets, External Secrets Operator, Vault)"

# Display secret names (not values)
echo ""
log_info "Created secrets in namespace '$NAMESPACE':"
kubectl get secrets -n "$NAMESPACE" | grep creatorvault
