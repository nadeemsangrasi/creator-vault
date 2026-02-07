# Health Probes Configuration

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Configure Kubernetes health probes for automatic pod recovery and traffic management

## Overview

Kubernetes uses three types of health probes to manage pod lifecycle and traffic routing:

1. **Startup Probe**: Determines when a container has started successfully
2. **Liveness Probe**: Detects when a container is unhealthy and needs restart
3. **Readiness Probe**: Determines when a container is ready to accept traffic

## Probe Types

### Startup Probe

**Purpose**: Protect slow-starting containers from being killed by liveness probe

**When to use:**
- Applications with long initialization times
- Applications that need to load large datasets on startup
- Applications that run migrations or setup tasks

**Configuration:**
```yaml
startupProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 0
  periodSeconds: 10
  timeoutSeconds: 3
  successThreshold: 1
  failureThreshold: 30  # 30 * 10s = 5 minutes max startup time
```

### Liveness Probe

**Purpose**: Detect when a container is in a broken state and needs restart

**When to use:**
- Detect deadlocks
- Detect infinite loops
- Detect unrecoverable errors

**Configuration:**
```yaml
livenessProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 30
  periodSeconds: 10
  timeoutSeconds: 5
  successThreshold: 1
  failureThreshold: 3  # Restart after 3 consecutive failures
```

### Readiness Probe

**Purpose**: Determine when a container is ready to accept traffic

**When to use:**
- Wait for dependencies to be available
- Wait for caches to warm up
- Temporarily remove pod from service during maintenance

**Configuration:**
```yaml
readinessProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 10
  periodSeconds: 5
  timeoutSeconds: 3
  successThreshold: 1
  failureThreshold: 3  # Remove from service after 3 consecutive failures
```

## CreatorVault Configuration

### Frontend Probes

**Endpoint**: `/api/health`

**Development (values-dev.yaml):**
```yaml
livenessProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 60      # Wait 60s before first check
  periodSeconds: 30            # Check every 30s
  timeoutSeconds: 10           # Allow 10s for response
  failureThreshold: 5          # Restart after 5 failures (2.5 min)

readinessProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 30      # Wait 30s before first check
  periodSeconds: 10            # Check every 10s
  timeoutSeconds: 5            # Allow 5s for response
  failureThreshold: 5          # Remove from service after 5 failures

startupProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 0       # Start checking immediately
  periodSeconds: 15            # Check every 15s
  timeoutSeconds: 5            # Allow 5s for response
  failureThreshold: 40         # Allow 10 minutes for startup (40 * 15s)
```

**Production (values-prod.yaml):**
```yaml
livenessProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 30      # Wait 30s before first check
  periodSeconds: 10            # Check every 10s
  timeoutSeconds: 5            # Allow 5s for response
  failureThreshold: 3          # Restart after 3 failures (30s)

readinessProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 10      # Wait 10s before first check
  periodSeconds: 5             # Check every 5s
  timeoutSeconds: 3            # Allow 3s for response
  failureThreshold: 3          # Remove from service after 3 failures

startupProbe:
  httpGet:
    path: /api/health
    port: 3000
  initialDelaySeconds: 0       # Start checking immediately
  periodSeconds: 10            # Check every 10s
  timeoutSeconds: 3            # Allow 3s for response
  failureThreshold: 30         # Allow 5 minutes for startup (30 * 10s)
```

### Backend Probes

**Endpoint**: `/health`

**Development (values-dev.yaml):**
```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 60      # Wait 60s before first check
  periodSeconds: 30            # Check every 30s
  timeoutSeconds: 10           # Allow 10s for response
  failureThreshold: 5          # Restart after 5 failures (2.5 min)

readinessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 30      # Wait 30s before first check
  periodSeconds: 10            # Check every 10s
  timeoutSeconds: 5            # Allow 5s for response
  failureThreshold: 5          # Remove from service after 5 failures

startupProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 0       # Start checking immediately
  periodSeconds: 15            # Check every 15s
  timeoutSeconds: 5            # Allow 5s for response
  failureThreshold: 40         # Allow 10 minutes for startup (40 * 15s)
```

**Production (values-prod.yaml):**
```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 30      # Wait 30s before first check
  periodSeconds: 10            # Check every 10s
  timeoutSeconds: 5            # Allow 5s for response
  failureThreshold: 3          # Restart after 3 failures (30s)

readinessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 10      # Wait 10s before first check
  periodSeconds: 5             # Check every 5s
  timeoutSeconds: 3            # Allow 3s for response
  failureThreshold: 3          # Remove from service after 3 failures

startupProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 0       # Start checking immediately
  periodSeconds: 10            # Check every 10s
  timeoutSeconds: 3            # Allow 3s for response
  failureThreshold: 30         # Allow 5 minutes for startup (30 * 10s)
```

## Probe Timing Guidelines

### Initial Delay

- **Startup Probe**: Always 0 (start checking immediately)
- **Liveness Probe**: After expected startup time
- **Readiness Probe**: Shorter than liveness (can start checking sooner)

### Period

- **Startup Probe**: Longer intervals (10-15s) to avoid overwhelming starting container
- **Liveness Probe**: Moderate intervals (10-30s)
- **Readiness Probe**: Shorter intervals (5-10s) for faster traffic routing decisions

### Timeout

- **All Probes**: Should be less than period
- **Production**: Stricter timeouts (3-5s)
- **Development**: More relaxed timeouts (5-10s)

### Failure Threshold

- **Startup Probe**: High threshold (30-40) to allow long startup times
- **Liveness Probe**: Low threshold (3-5) to restart unhealthy pods quickly
- **Readiness Probe**: Low threshold (3-5) to remove unhealthy pods from service quickly

## Probe Behavior

### Startup Probe Active

- Liveness and readiness probes are **disabled**
- Container has time to start without being killed
- Once startup probe succeeds, liveness and readiness probes begin

### Liveness Probe Failure

- Container is **restarted**
- Pod status shows `CrashLoopBackOff` if repeatedly failing
- Restart count increments

### Readiness Probe Failure

- Pod is **removed from service endpoints**
- No traffic is routed to the pod
- Pod continues running (not restarted)
- Once probe succeeds, pod is added back to service

## Troubleshooting

### Pod Keeps Restarting

**Symptom**: Pod status shows `CrashLoopBackOff`

**Possible causes:**
1. Liveness probe failing (check probe configuration)
2. Application crashing on startup
3. Startup probe timeout too short

**Debug:**
```bash
# Check pod events
kubectl describe pod <pod-name> -n creatorvault

# Check liveness probe failures
kubectl get events -n creatorvault | grep Unhealthy

# Check application logs
kubectl logs <pod-name> -n creatorvault --previous
```

**Solutions:**
- Increase `initialDelaySeconds` for liveness probe
- Increase `failureThreshold` for startup probe
- Fix application startup issues

### Pod Not Receiving Traffic

**Symptom**: Pod is running but not receiving requests

**Possible causes:**
1. Readiness probe failing
2. Pod not added to service endpoints

**Debug:**
```bash
# Check readiness probe status
kubectl describe pod <pod-name> -n creatorvault | grep -A 5 Readiness

# Check service endpoints
kubectl get endpoints <service-name> -n creatorvault

# Test health endpoint manually
kubectl exec <pod-name> -n creatorvault -- curl -f http://localhost:3000/api/health
```

**Solutions:**
- Check health endpoint is responding correctly
- Increase `initialDelaySeconds` for readiness probe
- Fix application dependencies (database, external services)

### Slow Startup Causing Failures

**Symptom**: Pods fail during startup before application is ready

**Possible causes:**
1. Startup probe timeout too short
2. Application takes longer than expected to start

**Debug:**
```bash
# Check startup probe configuration
kubectl get pod <pod-name> -n creatorvault -o yaml | grep -A 10 startupProbe

# Check how long startup actually takes
kubectl logs <pod-name> -n creatorvault | grep -i "started\|ready"
```

**Solutions:**
- Increase `failureThreshold` for startup probe
- Increase `periodSeconds` for startup probe
- Optimize application startup time

## Best Practices

1. **Always use startup probe** for applications with variable startup times
2. **Set liveness probe initial delay** after expected startup time
3. **Use readiness probe** to handle temporary unavailability (e.g., during cache warming)
4. **Test probe endpoints** independently before deploying
5. **Monitor probe failures** in production
6. **Adjust timings** based on actual application behavior
7. **Use different timings** for dev vs prod environments
8. **Keep probe endpoints lightweight** (don't perform expensive operations)
9. **Return appropriate HTTP status codes** (200 for healthy, 503 for unhealthy)
10. **Log probe failures** for debugging

## References

- [Kubernetes Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Configure Liveness, Readiness and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
