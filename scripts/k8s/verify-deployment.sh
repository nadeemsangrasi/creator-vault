#!/bin/bash
# =============================================================================
# CreatorVault - Deployment Verification Script
# =============================================================================
# Purpose: Verify CreatorVault deployment health and functionality
# Usage: ./scripts/k8s/verify-deployment.sh [namespace]
# =============================================================================

set -e  # Exit on error
set -u  # Exit on undefined variable

# Configuration
DEFAULT_NAMESPACE="creatorvault"
NAMESPACE="${1:-$DEFAULT_NAMESPACE}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
PASSED=0
FAILED=0
WARNINGS=0

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    ((WARNINGS++))
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
    ((FAILED++))
}

log_pass() {
    echo -e "${GREEN}[PASS]${NC} $1"
    ((PASSED++))
}

log_step() {
    echo -e "${BLUE}[CHECK]${NC} $1"
}

# Check namespace exists
check_namespace() {
    log_step "Checking namespace..."

    if kubectl get namespace "$NAMESPACE" &> /dev/null; then
        log_pass "Namespace '$NAMESPACE' exists"
    else
        log_error "Namespace '$NAMESPACE' not found"
        return 1
    fi
}

# Check pods are running
check_pods() {
    log_step "Checking pod status..."

    # Backend pods
    local backend_pods=$(kubectl get pods -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-backend --no-headers 2>/dev/null | wc -l)
    if [ "$backend_pods" -gt 0 ]; then
        log_pass "Backend pods found: $backend_pods"

        # Check if all are running
        local running_backend=$(kubectl get pods -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-backend --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l)
        if [ "$running_backend" -eq "$backend_pods" ]; then
            log_pass "All backend pods are Running"
        else
            log_error "Only $running_backend/$backend_pods backend pods are Running"
        fi
    else
        log_error "No backend pods found"
    fi

    # Frontend pods
    local frontend_pods=$(kubectl get pods -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-frontend --no-headers 2>/dev/null | wc -l)
    if [ "$frontend_pods" -gt 0 ]; then
        log_pass "Frontend pods found: $frontend_pods"

        # Check if all are running
        local running_frontend=$(kubectl get pods -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-frontend --field-selector=status.phase=Running --no-headers 2>/dev/null | wc -l)
        if [ "$running_frontend" -eq "$frontend_pods" ]; then
            log_pass "All frontend pods are Running"
        else
            log_error "Only $running_frontend/$frontend_pods frontend pods are Running"
        fi
    else
        log_error "No frontend pods found"
    fi
}

# Check services exist
check_services() {
    log_step "Checking services..."

    # Backend service
    if kubectl get svc creatorvault-backend -n "$NAMESPACE" &> /dev/null; then
        log_pass "Backend service exists"

        # Check service type
        local svc_type=$(kubectl get svc creatorvault-backend -n "$NAMESPACE" -o jsonpath='{.spec.type}')
        if [ "$svc_type" = "ClusterIP" ]; then
            log_pass "Backend service type is ClusterIP (internal)"
        else
            log_warn "Backend service type is $svc_type (expected ClusterIP)"
        fi
    else
        log_error "Backend service not found"
    fi

    # Frontend service
    if kubectl get svc creatorvault-frontend -n "$NAMESPACE" &> /dev/null; then
        log_pass "Frontend service exists"

        # Check service type
        local svc_type=$(kubectl get svc creatorvault-frontend -n "$NAMESPACE" -o jsonpath='{.spec.type}')
        if [ "$svc_type" = "LoadBalancer" ]; then
            log_pass "Frontend service type is LoadBalancer (external)"

            # Check external IP
            local external_ip=$(kubectl get svc creatorvault-frontend -n "$NAMESPACE" -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
            if [ -n "$external_ip" ]; then
                log_pass "Frontend has external IP: $external_ip"
            else
                log_warn "Frontend external IP is pending (run 'minikube tunnel' if using Minikube)"
            fi
        else
            log_warn "Frontend service type is $svc_type (expected LoadBalancer)"
        fi
    else
        log_error "Frontend service not found"
    fi
}

# Check ConfigMaps
check_configmaps() {
    log_step "Checking ConfigMaps..."

    if kubectl get configmap creatorvault-backend-config -n "$NAMESPACE" &> /dev/null; then
        log_pass "Backend ConfigMap exists"
    else
        log_error "Backend ConfigMap not found"
    fi

    if kubectl get configmap creatorvault-frontend-config -n "$NAMESPACE" &> /dev/null; then
        log_pass "Frontend ConfigMap exists"
    else
        log_error "Frontend ConfigMap not found"
    fi
}

# Check Secrets
check_secrets() {
    log_step "Checking Secrets..."

    if kubectl get secret creatorvault-backend-secret -n "$NAMESPACE" &> /dev/null; then
        log_pass "Backend Secret exists"
    else
        log_error "Backend Secret not found"
    fi
}

# Check health endpoints
check_health() {
    log_step "Checking health endpoints..."

    # Backend health
    local backend_pod=$(kubectl get pod -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-backend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$backend_pod" ]; then
        if kubectl exec -n "$NAMESPACE" "$backend_pod" -- curl -sf http://localhost:8000/health &> /dev/null; then
            log_pass "Backend health endpoint responding"
        else
            log_error "Backend health endpoint not responding"
        fi
    else
        log_warn "Cannot check backend health (no pods found)"
    fi

    # Frontend health
    local frontend_pod=$(kubectl get pod -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-frontend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$frontend_pod" ]; then
        if kubectl exec -n "$NAMESPACE" "$frontend_pod" -- curl -sf http://localhost:3000/api/health &> /dev/null; then
            log_pass "Frontend health endpoint responding"
        else
            log_error "Frontend health endpoint not responding"
        fi
    else
        log_warn "Cannot check frontend health (no pods found)"
    fi
}

# Check pod logs for errors
check_logs() {
    log_step "Checking pod logs for errors..."

    # Backend logs
    local backend_pod=$(kubectl get pod -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-backend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$backend_pod" ]; then
        local error_count=$(kubectl logs -n "$NAMESPACE" "$backend_pod" --tail=100 2>/dev/null | grep -i "error\|exception\|fatal" | wc -l)
        if [ "$error_count" -eq 0 ]; then
            log_pass "No errors in backend logs (last 100 lines)"
        else
            log_warn "Found $error_count error messages in backend logs"
        fi
    fi

    # Frontend logs
    local frontend_pod=$(kubectl get pod -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-frontend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$frontend_pod" ]; then
        local error_count=$(kubectl logs -n "$NAMESPACE" "$frontend_pod" --tail=100 2>/dev/null | grep -i "error\|exception\|fatal" | wc -l)
        if [ "$error_count" -eq 0 ]; then
            log_pass "No errors in frontend logs (last 100 lines)"
        else
            log_warn "Found $error_count error messages in frontend logs"
        fi
    fi
}

# Check resource usage
check_resources() {
    log_step "Checking resource usage..."

    # Check if metrics-server is available
    if ! kubectl top nodes &> /dev/null; then
        log_warn "Metrics server not available (cannot check resource usage)"
        return
    fi

    # Backend resource usage
    local backend_pod=$(kubectl get pod -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-backend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$backend_pod" ]; then
        local cpu=$(kubectl top pod -n "$NAMESPACE" "$backend_pod" --no-headers 2>/dev/null | awk '{print $2}')
        local memory=$(kubectl top pod -n "$NAMESPACE" "$backend_pod" --no-headers 2>/dev/null | awk '{print $3}')
        log_pass "Backend resource usage: CPU=$cpu, Memory=$memory"
    fi

    # Frontend resource usage
    local frontend_pod=$(kubectl get pod -n "$NAMESPACE" -l app.kubernetes.io/name=creatorvault-frontend -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
    if [ -n "$frontend_pod" ]; then
        local cpu=$(kubectl top pod -n "$NAMESPACE" "$frontend_pod" --no-headers 2>/dev/null | awk '{print $2}')
        local memory=$(kubectl top pod -n "$NAMESPACE" "$frontend_pod" --no-headers 2>/dev/null | awk '{print $3}')
        log_pass "Frontend resource usage: CPU=$cpu, Memory=$memory"
    fi
}

# Display summary
display_summary() {
    echo ""
    echo "==================================================================="
    echo "Verification Summary"
    echo "==================================================================="
    echo ""
    echo -e "${GREEN}Passed:${NC} $PASSED"
    echo -e "${YELLOW}Warnings:${NC} $WARNINGS"
    echo -e "${RED}Failed:${NC} $FAILED"
    echo ""

    if [ "$FAILED" -eq 0 ]; then
        echo -e "${GREEN}✓ Deployment verification PASSED${NC}"
        echo ""
        return 0
    else
        echo -e "${RED}✗ Deployment verification FAILED${NC}"
        echo ""
        echo "Troubleshooting:"
        echo "  1. Check pod status: kubectl get pods -n $NAMESPACE"
        echo "  2. Check pod logs: kubectl logs -n $NAMESPACE <pod-name>"
        echo "  3. Describe pod: kubectl describe pod -n $NAMESPACE <pod-name>"
        echo "  4. Check events: kubectl get events -n $NAMESPACE --sort-by='.lastTimestamp'"
        echo ""
        return 1
    fi
}

# Main execution
main() {
    log_info "Starting deployment verification for namespace: $NAMESPACE"
    echo ""

    check_namespace || exit 1
    check_pods
    check_services
    check_configmaps
    check_secrets
    check_health
    check_logs
    check_resources

    display_summary
}

# Run main function
main
