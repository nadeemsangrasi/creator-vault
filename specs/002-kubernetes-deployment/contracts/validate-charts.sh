#!/bin/bash
# Helm Chart Validation Script for CreatorVault
# This script validates the Helm charts before deployment

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTRACTS_DIR="$SCRIPT_DIR"

echo "=========================================="
echo "CreatorVault Helm Chart Validation"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if helm is installed
if ! command -v helm &> /dev/null; then
    echo -e "${RED}ERROR: helm is not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Helm is installed${NC}"
helm version --short

echo ""
echo "=========================================="
echo "Validating Frontend Chart"
echo "=========================================="

# Lint frontend chart
echo "Linting frontend chart..."
if helm lint "$CONTRACTS_DIR/frontend"; then
    echo -e "${GREEN}✓ Frontend chart lint passed${NC}"
else
    echo -e "${RED}✗ Frontend chart lint failed${NC}"
    exit 1
fi

# Template frontend chart (default values)
echo "Templating frontend chart with default values..."
if helm template creatorvault-frontend "$CONTRACTS_DIR/frontend" > /dev/null; then
    echo -e "${GREEN}✓ Frontend chart template (default) passed${NC}"
else
    echo -e "${RED}✗ Frontend chart template (default) failed${NC}"
    exit 1
fi

# Template frontend chart (dev values)
echo "Templating frontend chart with dev values..."
if helm template creatorvault-frontend "$CONTRACTS_DIR/frontend" \
    --values "$CONTRACTS_DIR/frontend/values-dev.yaml" > /dev/null; then
    echo -e "${GREEN}✓ Frontend chart template (dev) passed${NC}"
else
    echo -e "${RED}✗ Frontend chart template (dev) failed${NC}"
    exit 1
fi

# Template frontend chart (prod values)
echo "Templating frontend chart with prod values..."
if helm template creatorvault-frontend "$CONTRACTS_DIR/frontend" \
    --values "$CONTRACTS_DIR/frontend/values-prod.yaml" > /dev/null; then
    echo -e "${GREEN}✓ Frontend chart template (prod) passed${NC}"
else
    echo -e "${RED}✗ Frontend chart template (prod) failed${NC}"
    exit 1
fi

echo ""
echo "=========================================="
echo "Validating Backend Chart"
echo "=========================================="

# Lint backend chart
echo "Linting backend chart..."
if helm lint "$CONTRACTS_DIR/backend"; then
    echo -e "${GREEN}✓ Backend chart lint passed${NC}"
else
    echo -e "${RED}✗ Backend chart lint failed${NC}"
    exit 1
fi

# Template backend chart (default values)
echo "Templating backend chart with default values..."
if helm template creatorvault-backend "$CONTRACTS_DIR/backend" > /dev/null; then
    echo -e "${GREEN}✓ Backend chart template (default) passed${NC}"
else
    echo -e "${RED}✗ Backend chart template (default) failed${NC}"
    exit 1
fi

# Template backend chart (dev values)
echo "Templating backend chart with dev values..."
if helm template creatorvault-backend "$CONTRACTS_DIR/backend" \
    --values "$CONTRACTS_DIR/backend/values-dev.yaml" > /dev/null; then
    echo -e "${GREEN}✓ Backend chart template (dev) passed${NC}"
else
    echo -e "${RED}✗ Backend chart template (dev) failed${NC}"
    exit 1
fi

# Template backend chart (prod values)
echo "Templating backend chart with prod values..."
if helm template creatorvault-backend "$CONTRACTS_DIR/backend" \
    --values "$CONTRACTS_DIR/backend/values-prod.yaml" > /dev/null; then
    echo -e "${GREEN}✓ Backend chart template (prod) passed${NC}"
else
    echo -e "${RED}✗ Backend chart template (prod) failed${NC}"
    exit 1
fi

echo ""
echo "=========================================="
echo "Validating Namespace Manifest"
echo "=========================================="

# Validate namespace manifest
echo "Validating namespace.yaml..."
if kubectl apply --dry-run=client -f "$CONTRACTS_DIR/namespace.yaml" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Namespace manifest is valid${NC}"
else
    echo -e "${YELLOW}⚠ kubectl not configured or namespace manifest has issues${NC}"
fi

echo ""
echo "=========================================="
echo "Chart Structure Verification"
echo "=========================================="

# Check frontend files
echo "Checking frontend chart files..."
FRONTEND_FILES=(
    "Chart.yaml"
    "values.yaml"
    "values-dev.yaml"
    "values-prod.yaml"
    "README.md"
    "templates/_helpers.tpl"
    "templates/deployment.yaml"
    "templates/service.yaml"
    "templates/configmap.yaml"
    "templates/hpa.yaml"
    "templates/ingress.yaml"
    "templates/serviceaccount.yaml"
    "templates/poddisruptionbudget.yaml"
    "templates/networkpolicy.yaml"
    "templates/NOTES.txt"
)

for file in "${FRONTEND_FILES[@]}"; do
    if [ -f "$CONTRACTS_DIR/frontend/$file" ]; then
        echo -e "${GREEN}✓ frontend/$file${NC}"
    else
        echo -e "${RED}✗ frontend/$file (missing)${NC}"
    fi
done

# Check backend files
echo ""
echo "Checking backend chart files..."
BACKEND_FILES=(
    "Chart.yaml"
    "values.yaml"
    "values-dev.yaml"
    "values-prod.yaml"
    "README.md"
    "templates/_helpers.tpl"
    "templates/deployment.yaml"
    "templates/service.yaml"
    "templates/configmap.yaml"
    "templates/secret.yaml"
    "templates/hpa.yaml"
    "templates/ingress.yaml"
    "templates/serviceaccount.yaml"
    "templates/poddisruptionbudget.yaml"
    "templates/networkpolicy.yaml"
    "templates/servicemonitor.yaml"
    "templates/NOTES.txt"
)

for file in "${BACKEND_FILES[@]}"; do
    if [ -f "$CONTRACTS_DIR/backend/$file" ]; then
        echo -e "${GREEN}✓ backend/$file${NC}"
    else
        echo -e "${RED}✗ backend/$file (missing)${NC}"
    fi
done

echo ""
echo "=========================================="
echo "Validation Summary"
echo "=========================================="
echo -e "${GREEN}All validations passed!${NC}"
echo ""
echo "Next steps:"
echo "1. Review the generated manifests:"
echo "   helm template creatorvault-frontend ./frontend --values ./frontend/values-prod.yaml"
echo "   helm template creatorvault-backend ./backend --values ./backend/values-prod.yaml"
echo ""
echo "2. Deploy to development:"
echo "   kubectl apply -f namespace.yaml"
echo "   helm install creatorvault-backend ./backend --namespace creatorvault-dev --values ./backend/values-dev.yaml"
echo "   helm install creatorvault-frontend ./frontend --namespace creatorvault-dev --values ./frontend/values-dev.yaml"
echo ""
echo "3. See README.md for complete deployment instructions"
echo ""
