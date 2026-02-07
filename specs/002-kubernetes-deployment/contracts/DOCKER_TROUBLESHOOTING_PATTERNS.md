# Docker AI Troubleshooting Patterns

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Common troubleshooting patterns and solutions using Docker AI assistance

## Overview

This guide provides proven troubleshooting patterns for common Docker issues using Docker AI (Gordon). Each pattern includes symptoms, diagnostic steps, and AI-assisted solutions.

## Troubleshooting Framework

### 1. Gather Information
- Collect error messages
- Check container logs
- Review Dockerfile
- Note recent changes

### 2. Consult Docker AI
- Provide specific error messages
- Share relevant configuration
- Ask targeted questions
- Request step-by-step guidance

### 3. Apply Solutions
- Test in isolation
- Verify fixes
- Document learnings
- Update documentation

## Common Troubleshooting Patterns

### Pattern 1: Container Won't Start

#### Symptoms
```bash
$ docker run creatorvault-backend
Error: container exits immediately
Exit code: 1
```

#### Diagnostic Steps

**1. Check logs:**
```bash
docker logs <container-id>
```

**2. Ask Docker AI:**
```
My container exits immediately with code 1. Here are the logs:

[Paste logs]

Dockerfile:
[Paste Dockerfile]

What's causing this and how do I fix it?
```

#### Common Causes and Solutions

**Cause 1: Missing Dependencies**

**Docker AI Response:**
```
The error "ModuleNotFoundError: No module named 'fastapi'" indicates missing dependencies.

Solution:
1. Verify requirements.txt is copied before pip install:
   COPY requirements.txt .
   RUN pip install -r requirements.txt

2. Check if requirements.txt includes fastapi:
   fastapi>=0.115.0

3. Rebuild without cache:
   docker build --no-cache -t creatorvault-backend .
```

**Cause 2: Wrong Working Directory**

**Docker AI Response:**
```
The error "FileNotFoundError: [Errno 2] No such file or directory: 'main.py'"
suggests the working directory is incorrect.

Solution:
1. Set WORKDIR before copying files:
   WORKDIR /app
   COPY . .

2. Verify CMD uses correct path:
   CMD ["uvicorn", "main:app"]  # Not /app/main:app

3. Check file structure:
   docker run --rm creatorvault-backend ls -la
```

**Cause 3: Permission Issues**

**Docker AI Response:**
```
"Permission denied" errors often occur when running as non-root user.

Solution:
1. Set correct ownership when copying:
   COPY --chown=appuser:appuser . .

2. Ensure user has execute permissions:
   RUN chmod +x /app/entrypoint.sh

3. Verify user can access files:
   USER appuser
   RUN ls -la /app
```

### Pattern 2: Image Build Fails

#### Symptoms
```bash
$ docker build -t creatorvault-backend .
ERROR [stage-0 5/8] RUN pip install -r requirements.txt
```

#### Diagnostic Steps

**Ask Docker AI:**
```
My Docker build fails at the pip install step:

Error message:
[Paste error]

Dockerfile:
[Paste Dockerfile]

requirements.txt:
[Paste requirements.txt]

How do I fix this?
```

#### Common Causes and Solutions

**Cause 1: Network Issues**

**Docker AI Response:**
```
"Could not fetch URL" errors indicate network connectivity issues.

Solutions:
1. Check internet connection:
   ping pypi.org

2. Use a mirror if PyPI is blocked:
   RUN pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

3. Increase timeout:
   RUN pip install --timeout=300 -r requirements.txt

4. Use BuildKit with retry:
   # syntax=docker/dockerfile:1.4
   RUN --mount=type=cache,target=/root/.cache/pip \
       pip install -r requirements.txt
```

**Cause 2: Missing Build Dependencies**

**Docker AI Response:**
```
"error: command 'gcc' failed" means you need build tools.

Solution for slim images:
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && pip install -r requirements.txt \
    && apt-get purge -y gcc python3-dev \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

Or use multi-stage build:
FROM python:3.13 AS builder
RUN pip install -r requirements.txt

FROM python:3.13-slim
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
```

**Cause 3: Incompatible Dependencies**

**Docker AI Response:**
```
"ERROR: Cannot install package-a and package-b" indicates version conflicts.

Solutions:
1. Check dependency tree:
   pip install pipdeptree
   pipdeptree

2. Pin compatible versions:
   package-a==1.2.3
   package-b==4.5.6

3. Use uv for better resolution:
   RUN pip install uv
   RUN uv pip install -r requirements.txt
```

### Pattern 3: Container Performance Issues

#### Symptoms
```bash
Container is slow or unresponsive
High CPU/memory usage
```

#### Diagnostic Steps

**1. Check resource usage:**
```bash
docker stats <container-name>
```

**2. Ask Docker AI:**
```
My container is using excessive resources:

CPU: 95%
Memory: 1.8GB / 2GB

Application: FastAPI
Expected load: Low (development)

What could be causing this and how do I optimize?
```

#### Common Causes and Solutions

**Cause 1: Memory Leak**

**Docker AI Response:**
```
High memory usage that keeps growing suggests a memory leak.

Diagnosis:
1. Monitor over time:
   docker stats --no-stream <container> > stats.log
   # Wait 5 minutes
   docker stats --no-stream <container> >> stats.log

2. Profile application:
   # Add to Dockerfile
   RUN pip install memory-profiler

   # Run with profiling
   python -m memory_profiler main.py

3. Check for common leaks:
   - Unclosed database connections
   - Growing caches without limits
   - Event listeners not removed

Solutions:
1. Set memory limits:
   docker run -m 512m creatorvault-backend

2. Enable garbage collection:
   import gc
   gc.collect()

3. Use connection pooling:
   # In database.py
   engine = create_engine(url, pool_size=5, max_overflow=10)
```

**Cause 2: Inefficient Dockerfile**

**Docker AI Response:**
```
Large image size can cause slow startup and high memory usage.

Optimization:
1. Use slim base image:
   FROM python:3.13-slim

2. Multi-stage build:
   FROM python:3.13 AS builder
   FROM python:3.13-slim AS runtime

3. Remove unnecessary files:
   RUN rm -rf /var/lib/apt/lists/* \
       /root/.cache \
       /tmp/*

4. Optimize Python:
   ENV PYTHONUNBUFFERED=1 \
       PYTHONDONTWRITEBYTECODE=1
```

### Pattern 4: Networking Issues

#### Symptoms
```bash
Container cannot connect to other services
"Connection refused" errors
```

#### Diagnostic Steps

**Ask Docker AI:**
```
My frontend container cannot connect to backend:

Error: "Connection refused: http://backend:8000"

docker-compose.yml:
[Paste docker-compose.yml]

Network configuration:
[Paste network config]

How do I fix container networking?
```

#### Common Causes and Solutions

**Cause 1: Wrong Service Name**

**Docker AI Response:**
```
"Connection refused" often means wrong hostname or port.

In docker-compose, services communicate using service names:

✅ Correct:
http://backend:8000

❌ Wrong:
http://localhost:8000
http://127.0.0.1:8000

Solution:
1. Use service name from docker-compose.yml:
   services:
     backend:  # Use "backend" as hostname
       ...

2. Verify network:
   docker network ls
   docker network inspect <network-name>

3. Test connectivity:
   docker exec frontend ping backend
```

**Cause 2: Services on Different Networks**

**Docker AI Response:**
```
Containers must be on the same network to communicate.

Solution:
1. Define shared network:
   networks:
     app-network:
       driver: bridge

2. Attach services to network:
   services:
     backend:
       networks:
         - app-network
     frontend:
       networks:
         - app-network

3. Verify:
   docker network inspect app-network
```

**Cause 3: Port Not Exposed**

**Docker AI Response:**
```
"Connection refused" can mean port isn't exposed.

Solution:
1. Expose port in Dockerfile:
   EXPOSE 8000

2. Map port in docker-compose:
   ports:
     - "8000:8000"

3. Or use internal port only:
   expose:
     - "8000"  # Internal only, not published to host

4. Verify:
   docker port <container-name>
```

### Pattern 5: Volume and Persistence Issues

#### Symptoms
```bash
Data not persisting after container restart
Permission denied on mounted volumes
```

#### Diagnostic Steps

**Ask Docker AI:**
```
My data doesn't persist after container restart:

docker-compose.yml:
[Paste volume configuration]

Error (if any):
[Paste error]

How do I fix volume persistence?
```

#### Common Causes and Solutions

**Cause 1: Anonymous Volume**

**Docker AI Response:**
```
Anonymous volumes are deleted when container is removed.

❌ Wrong (anonymous):
docker run -v /app/data creatorvault-backend

✅ Correct (named):
docker run -v backend-data:/app/data creatorvault-backend

In docker-compose.yml:
services:
  backend:
    volumes:
      - backend-data:/app/data

volumes:
  backend-data:
    driver: local
```

**Cause 2: Volume Permission Issues**

**Docker AI Response:**
```
"Permission denied" on volumes occurs when user IDs don't match.

Solution:
1. Match container user UID to host:
   # In Dockerfile
   RUN useradd -u 1000 -r appuser
   USER appuser

2. Or fix permissions:
   docker run --user $(id -u):$(id -g) ...

3. Or change volume ownership:
   docker run --rm -v backend-data:/data alpine chown -R 1000:1000 /data
```

### Pattern 6: Health Check Failures

#### Symptoms
```bash
Container marked as unhealthy
Kubernetes pod restarts frequently
```

#### Diagnostic Steps

**Ask Docker AI:**
```
My container health check keeps failing:

HEALTHCHECK in Dockerfile:
[Paste HEALTHCHECK]

Container logs:
[Paste logs]

Why is the health check failing?
```

#### Common Causes and Solutions

**Cause 1: Incorrect Health Check Command**

**Docker AI Response:**
```
Health check must return exit code 0 for healthy.

Common issues:
1. curl not installed:
   ❌ CMD curl -f http://localhost:8000/health
   ✅ RUN apt-get install -y curl
      CMD curl -f http://localhost:8000/health

2. Wrong port:
   ❌ CMD curl -f http://localhost:8000/health
   ✅ CMD curl -f http://localhost:${PORT}/health

3. Endpoint doesn't exist:
   Verify: docker exec <container> curl http://localhost:8000/health

Solution:
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1
```

**Cause 2: Insufficient Start Period**

**Docker AI Response:**
```
Application needs more time to start than health check allows.

Solution:
Increase start-period:

❌ Too short:
HEALTHCHECK --start-period=5s ...

✅ Appropriate:
HEALTHCHECK --start-period=60s ...

For slow-starting apps:
HEALTHCHECK --start-period=120s ...

Verify startup time:
time docker run --rm creatorvault-backend python -c "import fastapi"
```

### Pattern 7: Build Context Too Large

#### Symptoms
```bash
$ docker build .
Sending build context to Docker daemon  2.5GB
Build takes very long
```

#### Diagnostic Steps

**Ask Docker AI:**
```
My Docker build context is 2.5GB and builds are very slow.

Project structure:
[Paste tree output]

How do I reduce build context size?
```

#### Solution

**Docker AI Response:**
```
Large build context slows down builds significantly.

Solution - Create .dockerignore:

# Version control
.git/
.gitignore

# Dependencies
node_modules/
venv/
.venv/
__pycache__/

# Build artifacts
dist/
build/
*.egg-info/

# IDE
.vscode/
.idea/
*.swp

# Documentation
docs/
*.md
!README.md

# Tests
tests/
.pytest_cache/

# Large files
*.log
*.sqlite
*.db

# Environment
.env*
!.env.example

Verify reduction:
docker build --no-cache . 2>&1 | grep "Sending build context"
```

## Troubleshooting Workflow

### Step 1: Identify the Problem

```
Ask Docker AI:
"What does exit code 137 mean?"
"Why is my container restarting?"
"What causes 'permission denied' in Docker?"
```

### Step 2: Gather Context

```
Provide to Docker AI:
- Error messages (full text)
- Dockerfile contents
- docker-compose.yml (if applicable)
- Recent changes
- Expected vs actual behavior
```

### Step 3: Get Diagnosis

```
Ask Docker AI:
"Based on this error and Dockerfile, what's the root cause?"
"What are the most likely reasons for this issue?"
```

### Step 4: Apply Solution

```
Ask Docker AI:
"Show me step-by-step how to fix this"
"What's the safest way to resolve this?"
"Are there any side effects I should watch for?"
```

### Step 5: Verify Fix

```
Ask Docker AI:
"How do I verify this fix worked?"
"What should I test to ensure no regressions?"
```

### Step 6: Prevent Recurrence

```
Ask Docker AI:
"How can I prevent this issue in the future?"
"What monitoring should I add?"
"Should I update my documentation?"
```

## Quick Reference

### Common Error Codes

| Exit Code | Meaning | Ask Docker AI |
|-----------|---------|---------------|
| 0 | Success | N/A |
| 1 | Application error | "Why did my app exit with code 1?" + logs |
| 125 | Docker daemon error | "What does exit code 125 mean?" |
| 126 | Command cannot execute | "How do I fix 'cannot execute' error?" |
| 127 | Command not found | "Why is my command not found in Docker?" |
| 137 | OOM killed | "My container was OOM killed, how do I fix?" |
| 139 | Segmentation fault | "What causes segfault in Docker?" |
| 143 | SIGTERM | "Why was my container terminated?" |

### Common Error Messages

**"no space left on device"**
```
Ask: "How do I clean up Docker disk space?"
```

**"Cannot connect to Docker daemon"**
```
Ask: "Docker daemon not running, how do I start it?"
```

**"image not found"**
```
Ask: "How do I troubleshoot 'image not found' error?"
```

**"port already allocated"**
```
Ask: "How do I fix 'port already allocated' error?"
```

## Best Practices

### 1. Be Specific

**❌ Vague:**
```
"My Docker isn't working"
```

**✅ Specific:**
```
"My FastAPI container exits with code 1. Logs show 'ModuleNotFoundError: fastapi'.
Dockerfile: [paste]. How do I fix this?"
```

### 2. Provide Context

Always include:
- Full error message
- Relevant configuration files
- What you've already tried
- Expected vs actual behavior

### 3. Test Solutions Incrementally

```bash
# Test each suggestion separately
docker build -t test:v1 .  # Test suggestion 1
docker build -t test:v2 .  # Test suggestion 2
# Compare results
```

### 4. Document Solutions

```markdown
## Issue: Container OOM Killed

**Cause**: Memory limit too low
**Solution**: Increased from 512MB to 2GB
**Verification**: docker stats shows stable memory usage
**Prevention**: Added memory monitoring alerts
```

## References

- [Docker AI Documentation](https://docs.docker.com/desktop/use-desktop/docker-ai/)
- [Docker Troubleshooting Guide](https://docs.docker.com/config/daemon/troubleshoot/)
- [Exit Codes Reference](https://docs.docker.com/engine/reference/run/#exit-status)
