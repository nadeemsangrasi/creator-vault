# Dockerfile Optimization Workflow with Docker AI

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Systematic workflow for optimizing Dockerfiles using Docker AI assistance

## Overview

This guide provides a step-by-step workflow for optimizing Dockerfiles using Docker AI (Gordon). Follow this process to systematically improve image size, build speed, security, and maintainability.

## Optimization Workflow

### Phase 1: Baseline Assessment

**Goal**: Establish current metrics before optimization

#### Step 1: Measure Current State

```bash
# Build current Dockerfile
time docker build -t creatorvault-backend:baseline ./backend

# Record metrics
docker images creatorvault-backend:baseline --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"

# Test functionality
docker run --rm creatorvault-backend:baseline python -c "import fastapi; print('OK')"

# Scan for vulnerabilities
docker scout cves creatorvault-backend:baseline
```

**Record Baseline Metrics:**
```
Image Size: _______ MB
Build Time: _______ seconds
Layers: _______
Vulnerabilities: _______ (Critical/High/Medium/Low)
```

#### Step 2: Analyze Current Dockerfile

**Prompt to Docker AI:**
```
Analyze this Dockerfile and provide a comprehensive assessment:

[Paste Dockerfile contents]

Evaluate:
1. Image size optimization opportunities
2. Build speed improvements
3. Security vulnerabilities
4. Best practice violations
5. Layer caching efficiency
6. Maintainability issues

Provide specific, actionable recommendations with expected impact.
```

**Document AI Feedback:**
- List all suggestions
- Note expected improvements
- Identify quick wins vs. complex changes
- Flag any breaking changes

### Phase 2: Size Optimization

**Goal**: Reduce image size by 50%+ without breaking functionality

#### Step 1: Base Image Optimization

**Current:**
```dockerfile
FROM python:3.13
```

**Ask Docker AI:**
```
What's the smallest Python 3.13 base image I can use for FastAPI?
Requirements:
- Must support psycopg3
- Must support uvicorn
- Must be production-ready
Compare: python:3.13, python:3.13-slim, python:3.13-alpine
```

**Expected Response:**
```
Recommendation: python:3.13-slim

Size comparison:
- python:3.13: ~1000MB
- python:3.13-slim: ~150MB (✅ Recommended)
- python:3.13-alpine: ~50MB (⚠️ May have issues with psycopg3)

python:3.13-slim is best because:
✅ 85% smaller than full image
✅ Compatible with all Python packages
✅ Includes essential system libraries
✅ Production-ready
❌ alpine may require additional build dependencies for psycopg3
```

**Apply Change:**
```dockerfile
FROM python:3.13-slim
```

**Measure Impact:**
```bash
docker build -t creatorvault-backend:slim ./backend
docker images | grep creatorvault-backend
```

#### Step 2: Multi-Stage Build

**Ask Docker AI:**
```
Convert this to a multi-stage build to exclude build dependencies:

[Paste current Dockerfile]

Requirements:
- Use uv for dependency management
- Separate build and runtime stages
- Minimize final image size
```

**Expected Response:**
```dockerfile
# Build stage
FROM python:3.13-slim AS builder

WORKDIR /app

# Install uv
RUN pip install --no-cache-dir uv

# Copy dependency files
COPY requirements.txt .

# Install dependencies to a virtual environment
RUN uv venv /app/.venv && \
    uv pip install --no-cache -r requirements.txt

# Runtime stage
FROM python:3.13-slim AS runtime

WORKDIR /app

# Copy only the virtual environment
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY . .

# Use virtual environment
ENV PATH="/app/.venv/bin:$PATH"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Measure Impact:**
```bash
docker build -t creatorvault-backend:multistage ./backend
docker images | grep creatorvault-backend
```

#### Step 3: Remove Unnecessary Files

**Ask Docker AI:**
```
What should I include in .dockerignore for a Python FastAPI project?
```

**Create/Update .dockerignore:**
```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
.venv/

# Testing
.pytest_cache/
.coverage
htmlcov/
.tox/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Git
.git/
.gitignore

# Documentation
docs/
*.md
!README.md

# CI/CD
.github/
.gitlab-ci.yml

# Development
.env.local
.env.development
docker-compose.yml
Dockerfile
```

**Measure Impact:**
```bash
# Check build context size
docker build --no-cache -t creatorvault-backend:optimized ./backend 2>&1 | grep "Sending build context"
```

#### Step 4: Optimize Layer Caching

**Ask Docker AI:**
```
Optimize this Dockerfile for layer caching:

[Paste Dockerfile]

Focus on:
- Ordering commands by change frequency
- Separating dependency installation from code copy
- Maximizing cache hits during development
```

**Apply Optimizations:**
```dockerfile
FROM python:3.13-slim

WORKDIR /app

# Install system dependencies (rarely changes)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv (rarely changes)
RUN pip install --no-cache-dir uv

# Copy dependency files only (changes less frequently than code)
COPY requirements.txt .

# Install dependencies (cached unless requirements.txt changes)
RUN uv pip install --system --no-cache -r requirements.txt

# Copy application code (changes frequently)
COPY . .

# Runtime configuration
ENV PORT=8000
EXPOSE ${PORT}

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Measure Impact:**
```bash
# First build (cold cache)
time docker build -t creatorvault-backend:cached ./backend

# Second build (warm cache, no code changes)
time docker build -t creatorvault-backend:cached ./backend

# Third build (warm cache, code change only)
touch backend/main.py
time docker build -t creatorvault-backend:cached ./backend
```

### Phase 3: Security Hardening

**Goal**: Eliminate security vulnerabilities and follow security best practices

#### Step 1: Non-Root User

**Ask Docker AI:**
```
Add a non-root user to this Dockerfile:

[Paste Dockerfile]

Requirements:
- User should have minimal permissions
- Application files should be owned by this user
- No sudo access needed
```

**Apply Changes:**
```dockerfile
FROM python:3.13-slim

WORKDIR /app

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Install dependencies as root
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

# Copy application and set ownership
COPY --chown=appuser:appuser . .

# Switch to non-root user
USER appuser

ENV PORT=8000
EXPOSE ${PORT}

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Verify:**
```bash
docker run --rm creatorvault-backend:secure whoami
# Should output: appuser
```

#### Step 2: Vulnerability Scanning

**Ask Docker AI:**
```
How do I scan my Docker image for vulnerabilities and fix them?
```

**Scan Image:**
```bash
# Scan with Docker Scout
docker scout cves creatorvault-backend:secure

# Get recommendations
docker scout recommendations creatorvault-backend:secure

# Compare with base image
docker scout compare --to python:3.13-slim creatorvault-backend:secure
```

**Fix Vulnerabilities:**
```bash
# Update base image to latest patch version
# In Dockerfile:
FROM python:3.13.1-slim  # Specific patch version

# Update dependencies
pip list --outdated
uv pip install --upgrade <package>
```

#### Step 3: Security Context

**Ask Docker AI:**
```
What security settings should I add to my Dockerfile?
```

**Apply Security Settings:**
```dockerfile
FROM python:3.13-slim

# Set security labels
LABEL security.scan="enabled" \
      security.non-root="true" \
      security.readonly-rootfs="false"

WORKDIR /app

# Create non-root user with specific UID/GID
RUN groupadd -r -g 1000 appuser && \
    useradd -r -u 1000 -g appuser appuser

# Install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

# Copy application
COPY --chown=appuser:appuser . .

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

ENV PORT=8000
EXPOSE ${PORT}

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Phase 4: Build Speed Optimization

**Goal**: Reduce build time by 50%+

#### Step 1: Enable BuildKit

**Ask Docker AI:**
```
How do I use BuildKit to speed up my Docker builds?
```

**Enable BuildKit:**
```bash
# Set environment variable
export DOCKER_BUILDKIT=1

# Or in docker-compose.yml
version: '3.8'
services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
      args:
        BUILDKIT_INLINE_CACHE: 1
```

**Measure Impact:**
```bash
# Without BuildKit
time docker build -t test:nobuildkit ./backend

# With BuildKit
export DOCKER_BUILDKIT=1
time docker build -t test:buildkit ./backend
```

#### Step 2: Cache Mounts

**Ask Docker AI:**
```
How do I use BuildKit cache mounts to speed up pip/uv installations?
```

**Apply Cache Mounts:**
```dockerfile
# syntax=docker/dockerfile:1.4

FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Use cache mount for pip
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir uv

COPY requirements.txt .

# Use cache mount for uv
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Measure Impact:**
```bash
# First build (cold cache)
time docker build -t test:cache1 ./backend

# Second build (warm cache)
time docker build -t test:cache2 ./backend
```

#### Step 3: Parallel Builds

**Ask Docker AI:**
```
How can I parallelize my multi-stage Docker build?
```

**Optimize for Parallelism:**
```dockerfile
# syntax=docker/dockerfile:1.4

# Dependencies stage (can run in parallel with other stages)
FROM python:3.13-slim AS deps
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/pip pip install uv
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --system -r requirements.txt

# Build stage (can run in parallel)
FROM python:3.13-slim AS builder
WORKDIR /app
COPY . .
# Any build steps here

# Runtime stage (depends on deps and builder)
FROM python:3.13-slim AS runtime
WORKDIR /app
COPY --from=deps /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /app .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Phase 5: Validation and Testing

**Goal**: Ensure optimizations don't break functionality

#### Step 1: Functional Testing

```bash
# Build optimized image
docker build -t creatorvault-backend:optimized ./backend

# Test basic functionality
docker run --rm creatorvault-backend:optimized python -c "import fastapi; print('OK')"

# Test application startup
docker run --rm -p 8000:8000 creatorvault-backend:optimized &
sleep 5
curl http://localhost:8000/health
docker stop $(docker ps -q --filter ancestor=creatorvault-backend:optimized)

# Run tests in container
docker run --rm creatorvault-backend:optimized pytest
```

#### Step 2: Performance Testing

```bash
# Compare startup time
time docker run --rm creatorvault-backend:baseline python -c "import fastapi"
time docker run --rm creatorvault-backend:optimized python -c "import fastapi"

# Compare memory usage
docker stats --no-stream creatorvault-backend:baseline
docker stats --no-stream creatorvault-backend:optimized
```

#### Step 3: Security Validation

```bash
# Verify non-root user
docker run --rm creatorvault-backend:optimized whoami

# Scan for vulnerabilities
docker scout cves creatorvault-backend:optimized

# Check for secrets
docker history creatorvault-backend:optimized --no-trunc | grep -i "secret\|password\|key"
```

### Phase 6: Documentation and Rollout

#### Step 1: Document Changes

**Create Optimization Report:**
```markdown
# Dockerfile Optimization Report

## Baseline Metrics
- Image Size: 1200 MB
- Build Time: 180 seconds
- Vulnerabilities: 15 (3 Critical, 5 High, 7 Medium)

## Optimizations Applied
1. Changed base image: python:3.13 → python:3.13-slim
2. Implemented multi-stage build
3. Added .dockerignore
4. Optimized layer caching
5. Added non-root user
6. Enabled BuildKit with cache mounts
7. Updated vulnerable dependencies

## Final Metrics
- Image Size: 250 MB (79% reduction)
- Build Time: 45 seconds (75% reduction)
- Vulnerabilities: 2 (0 Critical, 0 High, 2 Medium)

## Breaking Changes
- None

## Rollout Plan
1. Test in development
2. Deploy to staging
3. Monitor for issues
4. Deploy to production
```

#### Step 2: Update Documentation

```bash
# Update Dockerfile comments
# Update README.md with new build instructions
# Update CI/CD pipelines
# Update deployment guides
```

#### Step 3: Team Communication

```markdown
## Dockerfile Optimization Complete

We've optimized the backend Dockerfile with significant improvements:

**Benefits:**
- 79% smaller images (faster deployments)
- 75% faster builds (faster CI/CD)
- 87% fewer vulnerabilities (better security)

**Action Required:**
- Pull latest changes
- Rebuild images: `docker build -t creatorvault-backend:latest ./backend`
- Update local docker-compose if needed

**No Breaking Changes**
All functionality remains the same.
```

## Optimization Checklist

### Size Optimization
- [ ] Use slim/alpine base image
- [ ] Implement multi-stage build
- [ ] Add comprehensive .dockerignore
- [ ] Remove build dependencies from final image
- [ ] Combine RUN commands
- [ ] Clean up package manager caches

### Speed Optimization
- [ ] Enable BuildKit
- [ ] Use cache mounts
- [ ] Optimize layer order
- [ ] Parallelize multi-stage builds
- [ ] Use specific base image versions

### Security Optimization
- [ ] Run as non-root user
- [ ] Use specific image tags
- [ ] Scan for vulnerabilities
- [ ] Remove unnecessary packages
- [ ] Add health checks
- [ ] Set security labels

### Maintainability
- [ ] Add comments explaining decisions
- [ ] Use ARG for configurable values
- [ ] Document build requirements
- [ ] Version control Dockerfile
- [ ] Keep Dockerfile simple

## Common Pitfalls

### 1. Breaking Functionality

**Problem**: Optimization breaks the application

**Prevention:**
- Test after each change
- Use feature flags for risky changes
- Keep baseline image for comparison

### 2. Over-Optimization

**Problem**: Spending too much time on diminishing returns

**Solution:**
- Set target metrics (e.g., <500MB, <60s build)
- Stop when targets are met
- Focus on high-impact changes first

### 3. Security Regressions

**Problem**: Optimization introduces vulnerabilities

**Prevention:**
- Scan after each change
- Never disable security features for speed
- Use trusted base images

## References

- [Dockerfile Best Practices](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)
- [BuildKit Documentation](https://docs.docker.com/build/buildkit/)
- [Docker Scout](https://docs.docker.com/scout/)
- [Multi-stage Builds](https://docs.docker.com/build/building/multi-stage/)
