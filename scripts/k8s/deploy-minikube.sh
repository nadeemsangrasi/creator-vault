#!/bin/bash
# =============================================================================
# CreatorVault - Minikube Deployment Script
# =============================================================================
# Purpose: Deploy CreatorVault full-stack application to Minikube
# Usage: ./scripts/k8s/deploy-minikube.sh [environment]
# =============================================================================

set -e  # Exit on error
set -u  # Exit on undefined variable

# Configuration
DEFAULT_ENV="dev"
ENVIRONMENT="${1:-$DEFAULT_ENV}"
NAMESPACE="creatorvault"
HELM_CHARTS_DIR="k8s/helm"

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

# Check prerequisites
check_prerequisites() {
    log_step "Checking prerequisites..."

    # Check kubectl
    if ! command -v kubectl &> /dev/null; then
        log_error "kubectl is not installed. Please install kubectl."
        exit 1
    fi

    # Check helm
    if ! command -v helm &> /dev/null; then
        log_error "helm is not installed. Please install Helm."
        exit 1
    fi

    # Check minikube
    if ! command -v minikube &> /dev/null; then
        log_error "minikube is not installed. Please install Minikube."
        exit 1
    fi

    # Check if minikube is running
    if ! minikube status &> /dev/null; then
        log_warn "Minikube is not running."
        read -p "Start Minikube? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            log_info "Starting Minikube..."
            minikube start --cpus=4 --memory=8192
        else
            log_error "Cannot proceed without Minikube running."
            exit 1
        fi
    fi

    log_info "✓ All prerequisites met"
}

# Create namespace
create_namespace() {
    log_step "Creating namespace..."

    if kubectl get namespace "$NAMESPACE" &> /dev/null; then
        log_info "Namespace '$NAMESPACE' already exists"
    else
        kubectl apply -f "$HELM_CHARTS_DIR/namespace.yaml"
        log_info "✓ Namespace '$NAMESPACE' created"
    fi
}

# Setup secrets
setup_secrets() {
    log_step "Setting up secrets..."

    if kubectl get secret creatorvault-backend-secret -n "$NAMESPACE" &> /dev/null; then
        log_info "Secrets already exist"
        read -p "Recreate secrets? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            return
        fi
    fi

    # Run secret setup script
    if [ -f "scripts/k8s/setup-secrets.sh" ]; then
        bash scripts/k8s/setup-secrets.sh "$NAMESPACE"
    else
        log_warn "Secret setup script not found. Please create secrets manually."
    fi
}

# Deploy backend
deploy_backend() {
    log_step "Deploying backend..."

    local values_file="$HELM_CHARTS_DIR/creatorvault-backend/values-${ENVIRONMENT}.yaml"

    if [ ! -f "$values_file" ]; then
        log_warn "Values file not found: $values_file"
        log_info "Using default values.yaml"
        values_file="$HELM_CHARTS_DIR/creatorvault-backend/values.yaml"
    fi

    helm upgrade --install creatorvault-backend \
        "$HELM_CHARTS_DIR/creatorvault-backend" \
        --namespace "$NAMESPACE" \
        --values "$values_file" \
        --wait \
        --timeout 5m

    log_info "✓ Backend deployed"
}

# Deploy frontend
deploy_frontend() {
    log_step "Deploying frontend..."

    local values_file="$HELM_CHARTS_DIR/creatorvault-frontend/values-${ENVIRONMENT}.yaml"

    if [ ! -f "$values_file" ]; then
        log_warn "Values file not found: $values_file"
        log_info "Using default values.yaml"
        values_file="$HELM_CHARTS_DIR/creatorvault-frontend/values.yaml"
    fi

    helm upgrade --install creatorvault-frontend \
        "$HELM_CHARTS_DIR/creatorvault-frontend" \
        --namespace "$NAMESPACE" \
        --values "$values_file" \
        --wait \
        --timeout 5m

    log_info "✓ Frontend deployed"
}

# Wait for pods
wait_for_pods() {
    log_step "Waiting for pods to be ready..."

    kubectl wait --for=condition=ready pod \
        -l app.kubernetes.io/name=creatorvault-backend \
        -n "$NAMESPACE" \
        --timeout=300s

    kubectl wait --for=condition=ready pod \
        -l app.kubernetes.io/name=creatorvault-frontend \
        -n "$NAMESPACE" \
        --timeout=300s

    log_info "✓ All pods are ready"
}

# Display access information
display_access_info() {
    log_step "Deployment complete!"

    echo ""
    echo "==================================================================="
    echo "CreatorVault Deployment Information"
    echo "==================================================================="
    echo ""
    echo "Namespace: $NAMESPACE"
    echo "Environment: $ENVIRONMENT"
    echo ""

    # Get pod status
    echo "Pods:"
    kubectl get pods -n "$NAMESPACE"
    echo ""

    # Get service status
    echo "Services:"
    kubectl get svc -n "$NAMESPACE"
    echo ""

    # Frontend access
    echo "Frontend Access:"
    echo "  To access the frontend, run in a separate terminal:"
    echo "    minikube tunnel"
    echo ""
    echo "  Then get the external IP:"
    echo "    kubectl get svc creatorvault-frontend -n $NAMESPACE"
    echo ""
    echo "  Access the application at: http://<EXTERNAL-IP>:3000"
    echo ""

    # Backend access
    echo "Backend API:"
    echo "  Internal: http://creatorvault-backend.creatorvault.svc.cluster.local:8000"
    echo "  Port-forward: kubectl port-forward svc/creatorvault-backend -n $NAMESPACE 8000:8000"
    echo "  Then access at: http://localhost:8000"
    echo ""

    # Useful commands
    echo "Useful Commands:"
    echo "  View logs (backend): kubectl logs -n $NAMESPACE -l app.kubernetes.io/name=creatorvault-backend --tail=100 -f"
    echo "  View logs (frontend): kubectl logs -n $NAMESPACE -l app.kubernetes.io/name=creatorvault-frontend --tail=100 -f"
    echo "  Check health: kubectl exec -n $NAMESPACE deployment/creatorvault-backend -- curl http://localhost:8000/health"
    echo "  Restart backend: kubectl rollout restart deployment/creatorvault-backend -n $NAMESPACE"
    echo "  Restart frontend: kubectl rollout restart deployment/creatorvault-frontend -n $NAMESPACE"
    echo ""
    echo "==================================================================="
}

# Main execution
main() {
    log_info "Starting CreatorVault deployment to Minikube"
    log_info "Environment: $ENVIRONMENT"
    echo ""

    check_prerequisites
    create_namespace
    setup_secrets
    deploy_backend
    deploy_frontend
    wait_for_pods
    display_access_info

    log_info "Deployment completed successfully!"
}

# Run main function
main
