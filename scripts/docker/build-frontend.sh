#!/bin/bash
# =============================================================================
# CreatorVault Frontend - Docker Build Script
# =============================================================================
# Purpose: Build optimized Docker image for Next.js frontend
# Target: Image size <300MB
# Usage: ./scripts/docker/build-frontend.sh [tag]
# =============================================================================

set -e  # Exit on error
set -u  # Exit on undefined variable

# Configuration
IMAGE_NAME="creatorvault-frontend"
DEFAULT_TAG="latest"
TAG="${1:-$DEFAULT_TAG}"
DOCKERFILE_PATH="frontend/Dockerfile"
BUILD_CONTEXT="frontend"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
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

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    log_error "Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if Dockerfile exists
if [ ! -f "$DOCKERFILE_PATH" ]; then
    log_error "Dockerfile not found at $DOCKERFILE_PATH"
    exit 1
fi

# Build image
log_info "Building frontend Docker image..."
log_info "Image: $IMAGE_NAME:$TAG"
log_info "Context: $BUILD_CONTEXT"

docker build \
    -t "$IMAGE_NAME:$TAG" \
    -f "$DOCKERFILE_PATH" \
    "$BUILD_CONTEXT"

# Check build success
if [ $? -eq 0 ]; then
    log_info "Build successful!"

    # Get image size
    IMAGE_SIZE=$(docker images "$IMAGE_NAME:$TAG" --format "{{.Size}}")
    log_info "Image size: $IMAGE_SIZE"

    # Check if image size is under 300MB
    SIZE_BYTES=$(docker images "$IMAGE_NAME:$TAG" --format "{{.Size}}" | sed 's/MB//' | awk '{print $1}')
    if (( $(echo "$SIZE_BYTES < 300" | bc -l) )); then
        log_info "✓ Image size is under 300MB target"
    else
        log_warn "⚠ Image size exceeds 300MB target"
    fi

    # Display image details
    log_info "Image details:"
    docker images "$IMAGE_NAME:$TAG"

else
    log_error "Build failed!"
    exit 1
fi

log_info "Done!"
