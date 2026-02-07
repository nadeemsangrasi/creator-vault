# Docker AI (Gordon) Usage Guide

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Leverage Docker AI for Dockerfile optimization, troubleshooting, and best practices

## Overview

Docker AI (codenamed "Gordon") is an AI-powered assistant integrated into Docker Desktop that helps with Dockerfile optimization, container troubleshooting, and Docker best practices. This guide shows how to use Docker AI for CreatorVault deployment.

## What is Docker AI?

Docker AI is an intelligent assistant that:
- Analyzes Dockerfiles for optimization opportunities
- Suggests security improvements
- Helps troubleshoot container issues
- Provides best practice recommendations
- Explains Docker concepts and commands
- Generates Dockerfile snippets

## Prerequisites

- Docker Desktop 4.25+ (Docker AI is built-in)
- Docker account (free tier works)
- Docker Desktop running

## Accessing Docker AI

### Via Docker Desktop GUI

1. Open Docker Desktop
2. Click the "Ask Gordon" button in the top-right corner
3. Type your question or paste your Dockerfile

### Via Docker CLI (Experimental)

```bash
# Enable experimental features
export DOCKER_CLI_EXPERIMENTAL=enabled

# Ask Docker AI a question
docker ai "How can I optimize my Dockerfile?"
```

## Common Use Cases for CreatorVault

### 1. Dockerfile Optimization

**Scenario**: Optimize the backend Dockerfile for smaller image size and faster builds.

**Prompt to Docker AI:**
```
Analyze this Dockerfile and suggest optimizations for image size and build speed:

[Paste backend/Dockerfile contents]

Focus on:
- Multi-stage build improvements
- Layer caching optimization
- Reducing image size
- Security best practices
```

**Expected Suggestions:**
- Use specific base image versions
- Combine RUN commands to reduce layers
- Order commands by change frequency
- Use .dockerignore to exclude unnecessary files
- Leverage build cache effectively
- Use slim or alpine variants

**Example Interaction:**
```
You: "How can I reduce the size of my Python FastAPI Docker image?"

Gordon: "Here are several strategies to reduce your Python FastAPI image size:

1. Use python:3.13-slim instead of python:3.13
   - Saves ~800MB

2. Multi-stage build to exclude build dependencies:
   FROM python:3.13-slim as builder
   # Install build deps
   FROM python:3.13-slim as runtime
   # Copy only runtime artifacts

3. Use uv for faster dependency installation:
   RUN pip install uv
   RUN uv pip install --system -r requirements.txt

4. Remove pip cache:
   RUN pip install --no-cache-dir -r requirements.txt

5. Use .dockerignore to exclude:
   - __pycache__
   - *.pyc
   - .git
   - tests/
   - docs/

Would you like me to show a complete optimized Dockerfile?"
```

### 2. Security Hardening

**Prompt to Docker AI:**
```
Review this Dockerfile for security vulnerabilities and suggest improvements:

[Paste Dockerfile]

Check for:
- Running as root user
- Exposed secrets
- Vulnerable base images
- Unnecessary privileges
```

**Expected Suggestions:**
- Create non-root user
- Use specific image tags (not :latest)
- Scan for CVEs
- Drop unnecessary capabilities
- Use read-only root filesystem
- Set security context

**Example Interaction:**
```
You: "Is my Dockerfile secure? I'm running a FastAPI application."

Gordon: "Let me review your Dockerfile for security issues:

✅ Good practices:
- Using specific Python version (3.13)
- Multi-stage build
- HEALTHCHECK configured

⚠️ Security concerns:
1. Running as root user
   Fix: Add non-root user
   RUN addgroup --system app && adduser --system --group app
   USER app

2. Using :latest tag for base image
   Fix: Use specific version
   FROM python:3.13.1-slim

3. No vulnerability scanning
   Fix: Add to CI/CD
   docker scout cves <image>

4. Secrets might be in build context
   Fix: Use BuildKit secrets
   RUN --mount=type=secret,id=env cat /run/secrets/env

Would you like detailed examples for any of these fixes?"
```

### 3. Build Performance

**Prompt to Docker AI:**
```
My Docker build is slow. How can I speed it up?

Current build time: 5 minutes
Dockerfile: [paste contents]
```

**Expected Suggestions:**
- Enable BuildKit
- Optimize layer caching
- Use bind mounts for dependencies
- Parallelize multi-stage builds
- Use Docker layer caching in CI/CD

**Example Interaction:**
```
You: "My frontend Docker build takes 8 minutes. How can I make it faster?"

Gordon: "Here are strategies to speed up your Next.js build:

1. Enable BuildKit (2x faster):
   export DOCKER_BUILDKIT=1
   docker build .

2. Optimize layer order (cache npm install):
   # Copy package files first
   COPY package*.json ./
   RUN npm ci
   # Then copy source code
   COPY . .

3. Use npm ci instead of npm install:
   RUN npm ci --only=production

4. Leverage build cache in CI/CD:
   docker build --cache-from=myapp:latest .

5. Use .dockerignore:
   node_modules
   .next
   .git

6. Multi-stage build to exclude dev dependencies:
   FROM node:20-alpine AS deps
   FROM node:20-alpine AS builder
   FROM node:20-alpine AS runner

Expected improvement: 8min → 2-3min

Would you like me to show a complete optimized Dockerfile?"
```

### 4. Troubleshooting Container Issues

**Prompt to Docker AI:**
```
My container keeps crashing with exit code 137. What does this mean and how do I fix it?

Container: creatorvault-backend
Error: OOMKilled
```

**Expected Response:**
- Explain exit code 137 (OOM killed)
- Suggest increasing memory limits
- Recommend memory profiling
- Show how to check container logs

**Example Interaction:**
```
You: "My FastAPI container exits with code 137. What's wrong?"

Gordon: "Exit code 137 means your container was killed due to Out Of Memory (OOM).

Diagnosis:
1. Check memory usage:
   docker stats creatorvault-backend

2. Check container logs:
   docker logs creatorvault-backend

3. Inspect exit code:
   docker inspect creatorvault-backend --format='{{.State.ExitCode}}'

Solutions:
1. Increase memory limit:
   docker run -m 2g creatorvault-backend

2. In docker-compose.yml:
   services:
     backend:
       mem_limit: 2g
       mem_reservation: 1g

3. In Kubernetes:
   resources:
     limits:
       memory: 2Gi
     requests:
       memory: 1Gi

4. Profile memory usage:
   # Add memory profiling to your app
   pip install memory-profiler
   python -m memory_profiler main.py

5. Check for memory leaks:
   # Monitor over time
   docker stats --no-stream

Would you like help profiling your application's memory usage?"
```

### 5. Health Check Configuration

**Prompt to Docker AI:**
```
How should I configure HEALTHCHECK for my FastAPI application?

App: FastAPI on port 8000
Health endpoint: /health
```

**Expected Response:**
- Explain HEALTHCHECK syntax
- Suggest appropriate intervals
- Show curl vs wget options
- Recommend timeout values

**Example Interaction:**
```
You: "What's the best HEALTHCHECK configuration for FastAPI?"

Gordon: "Here's a production-ready HEALTHCHECK for FastAPI:

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

Explanation:
- interval=30s: Check every 30 seconds
- timeout=10s: Fail if check takes >10s
- start-period=60s: Grace period for app startup
- retries=3: Mark unhealthy after 3 failures

Alternative (if curl not available):
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

For production:
- Increase start-period if app takes longer to start
- Decrease interval for faster failure detection
- Adjust retries based on tolerance for flapping

Your /health endpoint should:
1. Return 200 OK when healthy
2. Check database connectivity
3. Check critical dependencies
4. Return quickly (<1s)

Would you like help implementing the health endpoint?"
```

## Workflow Integration

### During Development

**1. Dockerfile Creation:**
```
You: "Create a Dockerfile for a Python FastAPI app using uv package manager"

Gordon: [Generates optimized Dockerfile with best practices]

You: "Add health checks and non-root user"

Gordon: [Updates Dockerfile with security improvements]
```

**2. Build Optimization:**
```
You: "Why is my build slow?"

Gordon: [Analyzes build context and suggests improvements]

You: "Show me how to use BuildKit cache mounts"

Gordon: [Provides examples with --mount=type=cache]
```

**3. Debugging:**
```
You: "Container won't start, logs show 'permission denied'"

Gordon: [Explains file permission issues and suggests fixes]
```

### During CI/CD Setup

**1. Multi-platform Builds:**
```
You: "How do I build for both amd64 and arm64?"

Gordon: "Use Docker buildx for multi-platform builds:

# Create builder
docker buildx create --name multiplatform --use

# Build for multiple platforms
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  -t myapp:latest \
  --push \
  .

For CI/CD (GitHub Actions):
- name: Build multi-platform
  uses: docker/build-push-action@v5
  with:
    platforms: linux/amd64,linux/arm64
    push: true
    tags: myapp:latest
"
```

**2. Layer Caching:**
```
You: "How do I cache Docker layers in GitHub Actions?"

Gordon: [Provides complete GitHub Actions workflow with caching]
```

### During Production Deployment

**1. Image Scanning:**
```
You: "How do I scan my image for vulnerabilities?"

Gordon: "Use Docker Scout (built into Docker Desktop):

# Scan local image
docker scout cves creatorvault-backend:latest

# Get recommendations
docker scout recommendations creatorvault-backend:latest

# Compare with base image
docker scout compare --to python:3.13-slim creatorvault-backend:latest

In CI/CD:
- name: Scan image
  run: |
    docker scout cves ${{ env.IMAGE_NAME }}
    docker scout recommendations ${{ env.IMAGE_NAME }}
"
```

**2. Resource Optimization:**
```
You: "What resources should I allocate for my containers?"

Gordon: [Provides guidance based on app type and expected load]
```

## Best Practices

### 1. Iterative Optimization

Start with working Dockerfile, then optimize:

```
Iteration 1: Get it working
→ Ask Gordon: "Review this Dockerfile for correctness"

Iteration 2: Optimize size
→ Ask Gordon: "How can I reduce image size?"

Iteration 3: Improve security
→ Ask Gordon: "What security improvements can I make?"

Iteration 4: Speed up builds
→ Ask Gordon: "How can I make builds faster?"
```

### 2. Context-Specific Questions

Provide context for better answers:

**❌ Vague:**
```
"How do I optimize my Dockerfile?"
```

**✅ Specific:**
```
"How do I optimize my Python FastAPI Dockerfile?
- Current size: 1.2GB
- Build time: 5 minutes
- Using uv for dependencies
- Need to run as non-root
- Deploying to Kubernetes
[Paste Dockerfile]
"
```

### 3. Validate Suggestions

Always test Docker AI suggestions:

```bash
# Build with suggested changes
docker build -t test:latest .

# Verify image size
docker images test:latest

# Test container
docker run --rm test:latest

# Check for regressions
docker run --rm test:latest pytest
```

### 4. Learn from Explanations

Ask "why" to understand recommendations:

```
You: "Why should I use python:3.13-slim instead of python:3.13?"

Gordon: "python:3.13-slim is smaller because:
- Excludes unnecessary packages (gcc, build tools)
- Removes man pages and documentation
- Uses minimal base system

Size comparison:
- python:3.13: ~1GB
- python:3.13-slim: ~150MB
- python:3.13-alpine: ~50MB (but may have compatibility issues)

Use slim when:
✅ You don't need build tools in final image
✅ You want smaller images
✅ You're using multi-stage builds

Use full image when:
❌ You need to compile C extensions
❌ You need system libraries
❌ You're debugging and need tools
"
```

## Common Questions

### Q: How do I share my Dockerfile with Docker AI?

**A:** Copy and paste your Dockerfile into the Docker AI chat, or reference it:
```
"Analyze the Dockerfile in my current directory"
```

### Q: Can Docker AI access my local files?

**A:** Docker AI can analyze files you paste or reference, but doesn't have direct filesystem access. You need to provide the content.

### Q: How accurate are Docker AI suggestions?

**A:** Docker AI provides generally good suggestions based on best practices, but always:
- Test suggestions in development first
- Validate against your specific requirements
- Check for compatibility with your stack

### Q: Can Docker AI help with docker-compose?

**A:** Yes! Ask questions like:
```
"Review my docker-compose.yml for best practices"
"How do I add health checks to docker-compose?"
"What's wrong with my docker-compose networking?"
```

### Q: Does Docker AI work offline?

**A:** No, Docker AI requires internet connection as it's a cloud-based service.

## Limitations

**Docker AI cannot:**
- Execute commands on your system
- Access your filesystem directly
- Debug running containers automatically
- Make changes to your files
- Access private registries or credentials

**Docker AI can:**
- Analyze pasted Dockerfiles
- Suggest improvements
- Explain Docker concepts
- Generate example configurations
- Troubleshoot based on error messages you provide

## Integration with CreatorVault Workflow

### 1. Initial Dockerfile Creation
```
Ask Gordon → Review suggestions → Implement → Test → Iterate
```

### 2. Optimization Phase
```
Measure (size, speed) → Ask Gordon → Apply changes → Measure again → Validate
```

### 3. Troubleshooting
```
Encounter issue → Gather logs → Ask Gordon → Try solutions → Verify fix
```

### 4. Continuous Improvement
```
Monitor production → Identify issues → Consult Gordon → Implement fixes → Deploy
```

## References

- [Docker AI Documentation](https://docs.docker.com/desktop/use-desktop/docker-ai/)
- [Dockerfile Best Practices](https://docs.docker.com/develop/develop-images/dockerfile_best-practices/)
- [Docker BuildKit](https://docs.docker.com/build/buildkit/)
- [Docker Scout](https://docs.docker.com/scout/)

## Next Steps

1. Open Docker Desktop and try Docker AI
2. Paste CreatorVault Dockerfiles for analysis
3. Implement suggested optimizations
4. Measure improvements
5. Document learnings for team
