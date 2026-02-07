#!/bin/bash
# =============================================================================
# CreatorVault - Docker Image Push Script
# =============================================================================
# Purpose: Build and push Docker images to container registry
# Usage: ./scripts/docker/push-images.sh [registry] [tag] [options]
# =============================================================================

set -e  # Exit on error
set -u  # Exit on undefined variable

# Configuration
DEFAULT_REGISTRY="docker.io"
DEFAULT_TAG="latest"
BACKEND_IMAGE_NAME="creatorvault-backend"
FRONTEND_IMAGE_NAME="creatorvault-frontend"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Parse arguments
REGISTRY="${1:-$DEFAULT_REGISTRY}"
TAG="${2:-$DEFAULT_TAG}"
BUILD_BACKEND=true
BUILD_FRONTEND=true
PUSH_IMAGES=true
SKIP_BUILD=false
PLATFORM="linux/amd64"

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

show_usage() {
    cat << EOF
Usage: $0 [registry] [tag] [options]

Arguments:
  registry    Container registry (default: docker.io)
              Examples: docker.io, gcr.io/project-id, registry.example.com
  tag         Image tag (default: latest)
              Examples: v1.0.0, dev, staging

Options:
  --backend-only      Build and push only backend image
  --frontend-only     Build and push only frontend image
  --skip-build        Skip build, only push existing images
  --no-push           Build images but don't push to registry
  --platform PLATFORM Build for specific platform (default: linux/amd64)
                      Examples: linux/amd64, linux/arm64, linux/amd64,linux/arm64
  -h, --help          Show this help message

Examples:
  # Push to Docker Hub with tag v1.0.0
  $0 docker.io v1.0.0

  # Push to Google Container Registry
  $0 gcr.io/my-project v1.0.0

  # Push to private registry
  $0 registry.example.com v1.0.0

  # Build only backend for ARM64
  $0 docker.io v1.0.0 --backend-only --platform linux/arm64

  # Build but don't push (for testing)
  $0 docker.io v1.0.0 --no-push

Registry-specific examples:
  # Docker Hub
  $0 docker.io/username v1.0.0

  # Google Container Registry (GCR)
  $0 gcr.io/project-id v1.0.0

  # Amazon Elastic Container Registry (ECR)
  $0 123456789.dkr.ecr.us-west-2.amazonaws.com v1.0.0

  # Azure Container Registry (ACR)
  $0 myregistry.azurecr.io v1.0.0

  # GitHub Container Registry (GHCR)
  $0 ghcr.io/username v1.0.0
EOF
}

# Parse options
while [[ $# -gt 0 ]]; do
    case $1 in
        --backend-only)
            BUILD_FRONTEND=false
            shift
            ;;
        --frontend-only)
            BUILD_BACKEND=false
            shift
            ;;
        --skip-build)
            SKIP_BUILD=true
            shift
            ;;
        --no-push)
            PUSH_IMAGES=false
            shift
            ;;
        --platform)
            PLATFORM="$2"
            shift 2
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            # Assume it's registry or tag
            if [[ "$1" != "$REGISTRY" ]] && [[ "$1" != "$TAG" ]]; then
                shift
            else
                shift
            fi
            ;;
    esac
done

# Construct full image names
BACKEND_IMAGE="${REGISTRY}/${BACKEND_IMAGE_NAME}:${TAG}"
FRONTEND_IMAGE="${REGISTRY}/${FRONTEND_IMAGE_NAME}:${TAG}"

# Check prerequisites
check_prerequisites() {
    log_step "Checking prerequisites..."

    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker."
        exit 1
    fi

    # Check Docker daemon
    if ! docker info &> /dev/null; then
        log_error "Docker daemon is not running. Please start Docker."
        exit 1
    fi

    # Check if buildx is available for multi-platform builds
    if [[ "$PLATFORM" == *","* ]]; then
        if ! docker buildx version &> /dev/null; then
            log_error "Docker buildx is required for multi-platform builds."
            log_info "Install with: docker buildx install"
            exit 1
        fi
    fi

    log_info "✓ All prerequisites met"
}

# Check registry authentication
check_registry_auth() {
    log_step "Checking registry authentication..."

    # Extract registry host
    local registry_host=$(echo "$REGISTRY" | cut -d'/' -f1)

    # Try to authenticate (will use existing credentials)
    if docker login "$registry_host" --password-stdin < /dev/null &> /dev/null; then
        log_info "✓ Already authenticated to $registry_host"
    else
        log_warn "Not authenticated to $registry_host"
        log_info "Please authenticate with: docker login $registry_host"
        read -p "Continue anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# Build backend image
build_backend() {
    log_step "Building backend image..."

    local build_args=(
        "build"
        "-t" "$BACKEND_IMAGE"
        "-f" "backend/Dockerfile"
    )

    # Add platform if specified
    if [[ "$PLATFORM" == *","* ]]; then
        # Multi-platform build with buildx
        build_args=(
            "buildx" "build"
            "--platform" "$PLATFORM"
            "-t" "$BACKEND_IMAGE"
            "-f" "backend/Dockerfile"
        )
        if [ "$PUSH_IMAGES" = true ]; then
            build_args+=("--push")
        else
            build_args+=("--load")
        fi
    else
        build_args+=("--platform" "$PLATFORM")
    fi

    build_args+=("backend")

    log_info "Building: $BACKEND_IMAGE"
    log_info "Platform: $PLATFORM"

    if docker "${build_args[@]}"; then
        log_info "✓ Backend image built successfully"
    else
        log_error "Backend image build failed"
        exit 1
    fi
}

# Build frontend image
build_frontend() {
    log_step "Building frontend image..."

    local build_args=(
        "build"
        "-t" "$FRONTEND_IMAGE"
        "-f" "frontend/Dockerfile"
    )

    # Add platform if specified
    if [[ "$PLATFORM" == *","* ]]; then
        # Multi-platform build with buildx
        build_args=(
            "buildx" "build"
            "--platform" "$PLATFORM"
            "-t" "$FRONTEND_IMAGE"
            "-f" "frontend/Dockerfile"
        )
        if [ "$PUSH_IMAGES" = true ]; then
            build_args+=("--push")
        else
            build_args+=("--load")
        fi
    else
        build_args+=("--platform" "$PLATFORM")
    fi

    build_args+=("frontend")

    log_info "Building: $FRONTEND_IMAGE"
    log_info "Platform: $PLATFORM"

    if docker "${build_args[@]}"; then
        log_info "✓ Frontend image built successfully"
    else
        log_error "Frontend image build failed"
        exit 1
    fi
}

# Push images to registry
push_images() {
    if [ "$PUSH_IMAGES" = false ]; then
        log_info "Skipping push (--no-push flag set)"
        return
    fi

    # Skip if multi-platform build (already pushed)
    if [[ "$PLATFORM" == *","* ]]; then
        log_info "Images already pushed during multi-platform build"
        return
    fi

    log_step "Pushing images to registry..."

    if [ "$BUILD_BACKEND" = true ]; then
        log_info "Pushing: $BACKEND_IMAGE"
        if docker push "$BACKEND_IMAGE"; then
            log_info "✓ Backend image pushed successfully"
        else
            log_error "Backend image push failed"
            exit 1
        fi
    fi

    if [ "$BUILD_FRONTEND" = true ]; then
        log_info "Pushing: $FRONTEND_IMAGE"
        if docker push "$FRONTEND_IMAGE"; then
            log_info "✓ Frontend image pushed successfully"
        else
            log_error "Frontend image push failed"
            exit 1
        fi
    fi
}

# Display summary
display_summary() {
    echo ""
    echo "===================================================================="
    echo "Image Build and Push Summary"
    echo "===================================================================="
    echo ""
    echo "Registry: $REGISTRY"
    echo "Tag: $TAG"
    echo "Platform: $PLATFORM"
    echo ""

    if [ "$BUILD_BACKEND" = true ]; then
        echo "Backend Image:"
        echo "  Name: $BACKEND_IMAGE"
        if [ "$SKIP_BUILD" = false ]; then
            local size=$(docker images "$BACKEND_IMAGE" --format "{{.Size}}" 2>/dev/null || echo "N/A")
            echo "  Size: $size"
        fi
        echo "  Status: $([ "$PUSH_IMAGES" = true ] && echo "Pushed" || echo "Built (not pushed)")"
    fi

    if [ "$BUILD_FRONTEND" = true ]; then
        echo ""
        echo "Frontend Image:"
        echo "  Name: $FRONTEND_IMAGE"
        if [ "$SKIP_BUILD" = false ]; then
            local size=$(docker images "$FRONTEND_IMAGE" --format "{{.Size}}" 2>/dev/null || echo "N/A")
            echo "  Size: $size"
        fi
        echo "  Status: $([ "$PUSH_IMAGES" = true ] && echo "Pushed" || echo "Built (not pushed)")"
    fi

    echo ""
    echo "===================================================================="
    echo ""

    if [ "$PUSH_IMAGES" = true ]; then
        echo "Next Steps:"
        echo "  1. Update Kubernetes deployments with new image tags"
        echo "  2. Deploy to cluster:"
        echo ""
        if [ "$BUILD_BACKEND" = true ]; then
            echo "     kubectl set image deployment/creatorvault-backend \\"
            echo "       backend=$BACKEND_IMAGE -n creatorvault"
        fi
        if [ "$BUILD_FRONTEND" = true ]; then
            echo "     kubectl set image deployment/creatorvault-frontend \\"
            echo "       frontend=$FRONTEND_IMAGE -n creatorvault"
        fi
        echo ""
        echo "  Or use Helm upgrade:"
        if [ "$BUILD_BACKEND" = true ]; then
            echo "     helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \\"
            echo "       --set image.repository=${REGISTRY}/${BACKEND_IMAGE_NAME} \\"
            echo "       --set image.tag=${TAG} -n creatorvault"
        fi
        if [ "$BUILD_FRONTEND" = true ]; then
            echo "     helm upgrade creatorvault-frontend ./k8s/helm/creatorvault-frontend \\"
            echo "       --set image.repository=${REGISTRY}/${FRONTEND_IMAGE_NAME} \\"
            echo "       --set image.tag=${TAG} -n creatorvault"
        fi
    else
        echo "Images built locally. To push them, run:"
        if [ "$BUILD_BACKEND" = true ]; then
            echo "  docker push $BACKEND_IMAGE"
        fi
        if [ "$BUILD_FRONTEND" = true ]; then
            echo "  docker push $FRONTEND_IMAGE"
        fi
    fi

    echo ""
}

# Main execution
main() {
    log_info "Starting image build and push process"
    log_info "Registry: $REGISTRY"
    log_info "Tag: $TAG"
    echo ""

    check_prerequisites

    if [ "$PUSH_IMAGES" = true ]; then
        check_registry_auth
    fi

    if [ "$SKIP_BUILD" = false ]; then
        if [ "$BUILD_BACKEND" = true ]; then
            build_backend
        fi

        if [ "$BUILD_FRONTEND" = true ]; then
            build_frontend
        fi
    else
        log_info "Skipping build (--skip-build flag set)"
    fi

    if [ "$SKIP_BUILD" = false ] || [ "$PUSH_IMAGES" = true ]; then
        push_images
    fi

    display_summary

    log_info "Process completed successfully!"
}

# Run main function
main
