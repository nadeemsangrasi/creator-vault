# AI-Assisted Troubleshooting Workflows

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Comprehensive troubleshooting workflows using Docker AI, kubectl-ai, and Kagent together

## Overview

This guide provides end-to-end troubleshooting workflows that leverage all three AI tools (Docker AI, kubectl-ai, and Kagent) for maximum efficiency. Each workflow shows when and how to use each tool for optimal results.

## Tool Selection Matrix

| Scenario | Docker AI | kubectl-ai | Kagent | Best Tool |
|----------|-----------|------------|--------|-----------|
| Dockerfile issues | ✅ Primary | ❌ | ❌ | Docker AI |
| Image build failures | ✅ Primary | ❌ | ❌ | Docker AI |
| Container crashes | ✅ Good | ✅ Good | ✅ Best | Kagent |
| Pod issues | ❌ | ✅ Good | ✅ Best | Kagent |
| Service networking | ❌ | ✅ Good | ✅ Best | kubectl-ai |
| Resource optimization | ✅ Good | ✅ Good | ✅ Best | Kagent |
| Quick commands | ❌ | ✅ Best | ✅ Good | kubectl-ai |
| Continuous monitoring | ❌ | ❌ | ✅ Only | Kagent |
| Incident response | ❌ | ✅ Good | ✅ Best | Kagent |

## Workflow 1: Application Won't Start

### Symptoms
- Pods in CrashLoopBackOff
- Container exits immediately
- Application logs show errors

### Step-by-Step Troubleshooting

#### Phase 1: Initial Assessment (kubectl-ai)

```bash
# Quick status check
kubectl ai "show me the status of all pods in creatorvault namespace" -e

# Check recent events
kubectl ai "show me recent events for creatorvault namespace" -e

# Get pod details
kubectl ai "describe the backend pod that's crashing" -e
```

**Decision Point:**
- If issue is at **container level** (exit codes, image issues) → Go to Phase 2 (Docker AI)
- If issue is at **pod level** (scheduling, resources) → Go to Phase 3 (Kagent)
- If issue is **unclear** → Go to Phase 3 (Kagent for comprehensive analysis)

#### Phase 2: Container-Level Issues (Docker AI)

**Scenario: Exit code 1, application error**

```bash
# Get container logs
kubectl logs creatorvault-backend-xyz > backend.log

# Ask Docker AI
```

**Docker AI Prompt:**
```
My FastAPI container exits with code 1. Here are the logs:

[Paste logs from backend.log]

Dockerfile:
[Paste Dockerfile]

What's causing this and how do I fix it?
```

**Docker AI Analysis:**
```
The error "ModuleNotFoundError: No module named 'sqlmodel'" indicates missing dependencies.

Root Cause:
Your Dockerfile copies requirements.txt but installs dependencies before copying the file.

Current (incorrect):
RUN pip install -r requirements.txt
COPY requirements.txt .

Correct order:
COPY requirements.txt .
RUN pip install -r requirements.txt

Fix:
1. Update Dockerfile with correct order
2. Rebuild image: docker build -t creatorvault-backend:fixed .
3. Update Kubernetes deployment with new image
```

**Apply Fix:**
```bash
# Fix Dockerfile
vim backend/Dockerfile

# Rebuild
docker build -t creatorvault-backend:v1.0.1 ./backend

# Update deployment
kubectl set image deployment/creatorvault-backend \
  backend=creatorvault-backend:v1.0.1 -n creatorvault

# Verify
kubectl ai "check if backend pods are running now" -e
```

#### Phase 3: Pod-Level Issues (Kagent)

**Scenario: Exit code 137, OOMKilled**

```bash
# Comprehensive diagnosis
kagent diagnose pod creatorvault-backend-xyz
```

**Kagent Analysis:**
```
Root Cause: OOMKilled (exit code 137)
Memory Usage: 512Mi (at limit)
Memory Limit: 512Mi

Analysis:
- Pod consistently reaches memory limit before crash
- Memory usage increases steadily over 5 minutes
- No memory limit increase in recent deployments

Recommendations:
1. Immediate: Increase memory limit to 1Gi
2. Short-term: Investigate memory leak
3. Long-term: Implement memory monitoring

Apply immediate fix? (yes/no)
```

**Apply Fix:**
```bash
# Let Kagent apply the fix
kagent remediate apply --recommendation-id=REC-001

# Or manually
kubectl ai "increase backend memory limit to 1Gi" -e

# Monitor
kagent monitor pod creatorvault-backend --duration=10m
```

## Workflow 2: Service Not Accessible

### Symptoms
- Cannot reach service from browser
- Connection timeouts
- 502/503 errors

### Step-by-Step Troubleshooting

#### Phase 1: Service Discovery (kubectl-ai)

```bash
# Check service status
kubectl ai "show me the frontend service details" -e

# Check endpoints
kubectl ai "does the frontend service have endpoints?" -e

# Check LoadBalancer status
kubectl ai "what's the external IP of the frontend service?" -e
```

**Decision Point:**
- If **no endpoints** → Check pod status (Phase 2)
- If **no external IP** → Check LoadBalancer (Phase 3)
- If **endpoints exist but not accessible** → Check networking (Phase 4)

#### Phase 2: Pod Health Check (Kagent)

```bash
# Comprehensive health check
kagent health check --namespace creatorvault

# Diagnose specific deployment
kagent diagnose deployment creatorvault-frontend
```

**Kagent Analysis:**
```
Issue: Frontend pods failing readiness probe

Readiness Probe Status: Failing
Probe Configuration:
  httpGet: /api/health
  port: 3000
  initialDelaySeconds: 10
  periodSeconds: 5

Analysis:
- Health endpoint returns 404
- Application expects /health not /api/health
- Probe configuration mismatch

Recommendation:
Update readiness probe path to /health

Apply fix? (yes/no)
```

#### Phase 3: LoadBalancer Issues (kubectl-ai + Docker AI)

**For Minikube:**
```bash
# Check if tunnel is running
kubectl ai "is minikube tunnel running?"

# If not, start it
minikube tunnel
```

**For Cloud:**
```bash
# Check LoadBalancer provisioning
kubectl ai "show me LoadBalancer service events" -e

# Check cloud provider status
kubectl ai "describe the frontend service and show events" -e
```

#### Phase 4: Network Connectivity (kubectl-ai)

```bash
# Test internal connectivity
kubectl ai "test if frontend can reach backend" -e
# Generates: kubectl exec deployment/creatorvault-frontend -- curl http://creatorvault-backend:8000/health

# Check DNS resolution
kubectl ai "test DNS resolution for backend service" -e
# Generates: kubectl exec deployment/creatorvault-frontend -- nslookup creatorvault-backend

# Check network policies
kubectl ai "show me network policies affecting frontend" -e
```

## Workflow 3: Performance Issues

### Symptoms
- Slow response times
- High CPU/memory usage
- Frequent pod restarts

### Step-by-Step Troubleshooting

#### Phase 1: Resource Analysis (Kagent)

```bash
# Get comprehensive resource report
kagent capacity report --namespace creatorvault

# Analyze specific deployment
kagent analyze deployment creatorvault-backend
```

**Kagent Analysis:**
```
Performance Issues Detected:

1. High CPU Usage (85% average)
   - Backend pods consistently at 80-90% CPU
   - No CPU limits set
   - Recommendation: Set CPU limits and enable HPA

2. Memory Growth Pattern
   - Memory usage increases 50MB/hour
   - Suggests potential memory leak
   - Recommendation: Investigate and add monitoring

3. Inefficient Resource Allocation
   - No resource requests set
   - Pods competing for resources
   - Recommendation: Set appropriate requests/limits
```

#### Phase 2: Container Optimization (Docker AI)

**Optimize Dockerfile:**

**Docker AI Prompt:**
```
My FastAPI container is using high CPU and memory:

Current metrics:
- CPU: 85% average
- Memory: 1.5GB and growing
- Response time: 500ms (expected: 100ms)

Dockerfile:
[Paste Dockerfile]

How can I optimize the container for better performance?
```

**Docker AI Response:**
```
Performance Optimization Recommendations:

1. Use python:3.13-slim (smaller, faster startup)
2. Enable Python optimizations:
   ENV PYTHONUNBUFFERED=1
   ENV PYTHONDONTWRITEBYTECODE=1
   ENV PYTHONOPTIMIZE=2

3. Use multi-stage build to reduce image size
4. Optimize dependency installation with uv
5. Add health check for faster failure detection

Expected improvements:
- 30% faster startup
- 40% smaller image
- Better memory efficiency
```

#### Phase 3: Kubernetes Optimization (kubectl-ai)

```bash
# Set resource limits
kubectl ai "set backend CPU limit to 1000m and memory limit to 2Gi" -e

# Enable autoscaling
kubectl ai "create HPA for backend with target CPU 70%" -e

# Verify changes
kubectl ai "show me the resource configuration for backend" -e
```

#### Phase 4: Continuous Monitoring (Kagent)

```bash
# Enable continuous monitoring
kagent monitor start --namespace creatorvault

# Set up alerts
kagent alerts config \
  --cpu-threshold=80 \
  --memory-threshold=85 \
  --restart-threshold=3

# View monitoring dashboard
kagent dashboard
```

## Workflow 4: Deployment Failures

### Symptoms
- Helm deployment fails
- Pods stuck in Pending
- ImagePullBackOff errors

### Step-by-Step Troubleshooting

#### Phase 1: Deployment Status (kubectl-ai)

```bash
# Check deployment status
kubectl ai "show me the status of the backend deployment" -e

# Check rollout status
kubectl ai "show me the rollout status for backend" -e

# Check events
kubectl ai "show me events related to backend deployment" -e
```

#### Phase 2: Image Issues (Docker AI)

**Scenario: ImagePullBackOff**

```bash
# Get detailed error
kubectl describe pod creatorvault-backend-xyz | grep -A 10 "Events"
```

**Docker AI Prompt:**
```
My pod is in ImagePullBackOff state:

Error: Failed to pull image "creatorvault-backend:latest":
rpc error: code = Unknown desc = Error response from daemon:
pull access denied for creatorvault-backend, repository does not exist

How do I fix this?
```

**Docker AI Response:**
```
ImagePullBackOff indicates the image doesn't exist or isn't accessible.

Solutions:

1. Verify image exists locally:
   docker images | grep creatorvault-backend

2. If using local image in Minikube:
   eval $(minikube docker-env)
   docker build -t creatorvault-backend:latest ./backend

3. If using registry:
   docker tag creatorvault-backend:latest registry.example.com/creatorvault-backend:latest
   docker push registry.example.com/creatorvault-backend:latest

4. Update deployment to use correct image:
   kubectl set image deployment/creatorvault-backend backend=registry.example.com/creatorvault-backend:latest

5. For Minikube, set imagePullPolicy:
   imagePullPolicy: Never  # Use local image
```

#### Phase 3: Resource Constraints (Kagent)

**Scenario: Pods Stuck in Pending**

```bash
# Diagnose scheduling issues
kagent diagnose pod creatorvault-backend-xyz
```

**Kagent Analysis:**
```
Issue: Pod cannot be scheduled

Reason: Insufficient memory
Requested: 2Gi
Available: 1.5Gi on all nodes

Analysis:
- All nodes have insufficient memory
- Current memory usage: 85% across cluster
- No nodes can accommodate the pod

Recommendations:
1. Immediate: Reduce memory request to 1Gi
2. Short-term: Scale cluster (add node)
3. Long-term: Optimize memory usage

Apply immediate fix? (yes/no)
```

## Workflow 5: Database Connection Issues

### Symptoms
- Backend cannot connect to database
- Connection timeout errors
- Authentication failures

### Step-by-Step Troubleshooting

#### Phase 1: Configuration Check (kubectl-ai)

```bash
# Check secrets
kubectl ai "show me if the backend secret exists" -e

# Check environment variables
kubectl ai "what environment variables does the backend use?" -e

# Check ConfigMap
kubectl ai "show me the backend ConfigMap" -e
```

#### Phase 2: Connection Testing (kubectl-ai)

```bash
# Test database connectivity from pod
kubectl ai "test if backend can reach the database host" -e
# Generates: kubectl exec deployment/creatorvault-backend -- ping db-host

# Check DNS resolution
kubectl ai "resolve the database hostname from backend pod" -e

# Test port connectivity
kubectl ai "test if backend can connect to database port" -e
```

#### Phase 3: Logs Analysis (Kagent)

```bash
# Analyze logs for database errors
kagent diagnose deployment creatorvault-backend --focus=database
```

**Kagent Analysis:**
```
Database Connection Issues Detected:

Error Pattern: "psycopg.OperationalError: connection timeout"

Root Cause Analysis:
1. Database URL format incorrect
   Current: postgresql://user:pass@host:5432/db
   Expected: postgresql+psycopg://user:pass@host:5432/db

2. Connection pool exhausted
   Max connections: 5
   Active connections: 5
   Recommendation: Increase pool size to 10

3. Network latency high
   Average connection time: 5s
   Expected: <1s
   Recommendation: Check network policies

Apply fixes? (yes/no)
```

#### Phase 4: Secret Validation (Docker AI)

**Docker AI Prompt:**
```
My FastAPI app can't connect to PostgreSQL database.

Error: "psycopg.OperationalError: connection timeout"

Database configuration:
DATABASE_URL=postgresql://user:pass@neon.tech:5432/db

Using psycopg3 with SQLModel.

What's wrong with my configuration?
```

**Docker AI Response:**
```
The issue is the DATABASE_URL format for psycopg3.

psycopg3 requires the driver in the URL:

❌ Wrong:
postgresql://user:pass@host:5432/db

✅ Correct:
postgresql+psycopg://user:pass@host:5432/db

Also check:
1. Connection pooling configuration
2. Timeout settings
3. SSL mode (required for Neon)

Updated configuration:
DATABASE_URL=postgresql+psycopg://user:pass@neon.tech:5432/db?sslmode=require

In SQLModel:
engine = create_engine(
    database_url,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    pool_pre_ping=True
)
```

## Workflow 6: Post-Deployment Verification

### Complete Verification Process

#### Phase 1: Automated Checks (Kagent)

```bash
# Run comprehensive verification
kagent verify deployment creatorvault-backend
kagent verify deployment creatorvault-frontend

# Run health checks
kagent health check --namespace creatorvault
```

#### Phase 2: Manual Verification (kubectl-ai)

```bash
# Check all resources
kubectl ai "show me all resources in creatorvault namespace" -e

# Test endpoints
kubectl ai "test the backend health endpoint" -e
kubectl ai "test the frontend health endpoint" -e

# Check logs for errors
kubectl ai "show me any errors in backend logs" -e
kubectl ai "show me any errors in frontend logs" -e
```

#### Phase 3: Performance Validation (Kagent)

```bash
# Check resource usage
kagent capacity report --namespace creatorvault

# Monitor for 5 minutes
kagent monitor start --namespace creatorvault --duration=5m

# Get performance summary
kagent performance summary
```

## Best Practices

### 1. Start with the Right Tool

- **Quick queries** → kubectl-ai
- **Container issues** → Docker AI
- **Complex diagnosis** → Kagent
- **Continuous monitoring** → Kagent

### 2. Escalate Appropriately

```
kubectl-ai (quick check)
    ↓ (if complex)
Kagent (comprehensive analysis)
    ↓ (if container-specific)
Docker AI (container optimization)
```

### 3. Document Findings

```bash
# After resolving issue
kagent incident close <incident-id> --notes "
Issue: Backend OOMKilled
Root Cause: Memory limit too low
Solution: Increased from 512Mi to 1Gi
Prevention: Added memory monitoring alerts
"
```

### 4. Automate Common Fixes

```bash
# Create runbooks for common issues
kagent runbook create oom-recovery
kagent runbook create image-pull-fix
kagent runbook create service-recovery
```

## Troubleshooting Decision Tree

```
Issue Detected
    │
    ├─ Container won't start?
    │   ├─ Check logs (kubectl-ai)
    │   ├─ Analyze Dockerfile (Docker AI)
    │   └─ Diagnose pod (Kagent)
    │
    ├─ Service not accessible?
    │   ├─ Check service (kubectl-ai)
    │   ├─ Check endpoints (kubectl-ai)
    │   └─ Diagnose networking (Kagent)
    │
    ├─ Performance issues?
    │   ├─ Check resources (Kagent)
    │   ├─ Optimize container (Docker AI)
    │   └─ Scale deployment (kubectl-ai)
    │
    └─ Deployment failed?
        ├─ Check status (kubectl-ai)
        ├─ Check image (Docker AI)
        └─ Diagnose scheduling (Kagent)
```

## References

- [Docker AI Usage Guide](./DOCKER_AI_USAGE.md)
- [kubectl-ai Usage Guide](./KUBECTL_AI_USAGE.md)
- [Kagent Usage Guide](./KAGENT_USAGE.md)
- [Troubleshooting Guide](../TROUBLESHOOTING.md)
