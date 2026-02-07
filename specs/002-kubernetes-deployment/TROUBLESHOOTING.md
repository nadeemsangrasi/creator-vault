# Kubernetes Deployment Troubleshooting Guide

**Version**: 1.0.0
**Last Updated**: 2026-02-08

## Table of Contents

1. [Quick Diagnostics](#quick-diagnostics)
2. [Pod Issues](#pod-issues)
3. [Service Issues](#service-issues)
4. [Networking Issues](#networking-issues)
5. [Resource Issues](#resource-issues)
6. [Configuration Issues](#configuration-issues)
7. [Database Issues](#database-issues)
8. [Image Issues](#image-issues)
9. [Helm Issues](#helm-issues)
10. [Performance Issues](#performance-issues)

## Quick Diagnostics

### First Steps

When encountering issues, run these commands first:

```bash
# Check overall cluster health
kubectl get nodes
kubectl get pods -n creatorvault
kubectl get svc -n creatorvault

# Check recent events
kubectl get events -n creatorvault --sort-by='.lastTimestamp' | tail -20

# Check pod logs
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --tail=50
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-frontend --tail=50
```

### Common Commands

```bash
# Describe resources for detailed info
kubectl describe pod <pod-name> -n creatorvault
kubectl describe deployment <deployment-name> -n creatorvault
kubectl describe service <service-name> -n creatorvault

# Check resource usage
kubectl top pods -n creatorvault
kubectl top nodes

# Get pod shell access
kubectl exec -it <pod-name> -n creatorvault -- /bin/sh

# Port forward for local testing
kubectl port-forward svc/creatorvault-backend -n creatorvault 8000:8000
```

## Pod Issues

### Issue: Pods in CrashLoopBackOff

**Symptoms:**
```bash
$ kubectl get pods -n creatorvault
NAME                                   READY   STATUS             RESTARTS   AGE
creatorvault-backend-7d8f9c-xyz        0/1     CrashLoopBackOff   5          10m
```

**Diagnosis:**

```bash
# Check logs
kubectl logs creatorvault-backend-7d8f9c-xyz -n creatorvault

# Check previous logs if pod restarted
kubectl logs creatorvault-backend-7d8f9c-xyz -n creatorvault --previous

# Describe pod for events
kubectl describe pod creatorvault-backend-7d8f9c-xyz -n creatorvault
```

**Common Causes:**

#### 1. Application Error

**Symptoms in logs:**
```
ModuleNotFoundError: No module named 'fastapi'
ImportError: cannot import name 'create_engine'
```

**Solution:**
```bash
# Verify Dockerfile installs dependencies correctly
# Rebuild image with correct dependencies
docker build -t creatorvault-backend:fixed ./backend

# Update deployment
kubectl set image deployment/creatorvault-backend \
  backend=creatorvault-backend:fixed -n creatorvault
```

#### 2. Missing Environment Variables

**Symptoms in logs:**
```
KeyError: 'DATABASE_URL'
ValueError: BETTER_AUTH_SECRET not set
```

**Solution:**
```bash
# Check if secret exists
kubectl get secret creatorvault-backend-secret -n creatorvault

# Verify secret has required keys
kubectl get secret creatorvault-backend-secret -n creatorvault -o yaml

# Recreate secret if needed
kubectl delete secret creatorvault-backend-secret -n creatorvault
kubectl create secret generic creatorvault-backend-secret \
  --from-literal=database-url="postgresql+psycopg://..." \
  --from-literal=better-auth-secret="..." \
  -n creatorvault

# Restart deployment
kubectl rollout restart deployment/creatorvault-backend -n creatorvault
```

#### 3. Database Connection Failed

**Symptoms in logs:**
```
psycopg.OperationalError: connection timeout
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution:**
```bash
# Test database connectivity from pod
kubectl exec -n creatorvault deployment/creatorvault-backend -- \
  python -c "import psycopg; psycopg.connect('$DATABASE_URL')"

# Check DATABASE_URL format
# Should be: postgresql+psycopg://user:pass@host:5432/db?sslmode=require

# Update secret with correct URL
kubectl create secret generic creatorvault-backend-secret \
  --from-literal=database-url="postgresql+psycopg://..." \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart pods
kubectl rollout restart deployment/creatorvault-backend -n creatorvault
```

### Issue: Pods in Pending State

**Symptoms:**
```bash
$ kubectl get pods -n creatorvault
NAME                                   READY   STATUS    RESTARTS   AGE
creatorvault-backend-7d8f9c-xyz        0/1     Pending   0          5m
```

**Diagnosis:**

```bash
# Describe pod to see why it's pending
kubectl describe pod creatorvault-backend-7d8f9c-xyz -n creatorvault
```

**Common Causes:**

#### 1. Insufficient Resources

**Symptoms in events:**
```
0/3 nodes are available: 3 Insufficient memory.
0/3 nodes are available: 3 Insufficient cpu.
```

**Solution:**
```bash
# Check node resources
kubectl top nodes

# Check pod resource requests
kubectl get pod creatorvault-backend-7d8f9c-xyz -n creatorvault -o yaml | grep -A 5 resources

# Option 1: Reduce resource requests
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set resources.requests.memory=256Mi \
  --set resources.requests.cpu=100m

# Option 2: Add more nodes (cloud)
# GKE: gcloud container clusters resize creatorvault-cluster --num-nodes=4
# EKS: eksctl scale nodegroup --cluster=creatorvault-cluster --nodes=4
# Minikube: Increase resources and restart
```

#### 2. PersistentVolumeClaim Not Bound

**Symptoms in events:**
```
pod has unbound immediate PersistentVolumeClaims
```

**Solution:**
```bash
# Check PVC status
kubectl get pvc -n creatorvault

# Check if StorageClass exists
kubectl get storageclass

# For Minikube, ensure storage provisioner is enabled
minikube addons enable storage-provisioner

# Delete and recreate PVC if needed
kubectl delete pvc <pvc-name> -n creatorvault
kubectl apply -f <pvc-yaml>
```

### Issue: Pods in ImagePullBackOff

**Symptoms:**
```bash
$ kubectl get pods -n creatorvault
NAME                                   READY   STATUS             RESTARTS   AGE
creatorvault-backend-7d8f9c-xyz        0/1     ImagePullBackOff   0          2m
```

**Diagnosis:**

```bash
# Describe pod for image pull errors
kubectl describe pod creatorvault-backend-7d8f9c-xyz -n creatorvault | grep -A 10 "Events"
```

**Common Causes:**

#### 1. Image Not Found

**Symptoms in events:**
```
Failed to pull image "creatorvault-backend:latest": rpc error: code = Unknown desc = Error response from daemon: pull access denied
```

**Solution:**

**For Minikube:**
```bash
# Build image in Minikube's Docker daemon
eval $(minikube docker-env)
docker build -t creatorvault-backend:latest ./backend

# Update deployment to use local image
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set image.pullPolicy=Never
```

**For Registry:**
```bash
# Verify image exists in registry
docker pull registry.example.com/creatorvault-backend:v1.0.0

# If not, build and push
docker build -t registry.example.com/creatorvault-backend:v1.0.0 ./backend
docker push registry.example.com/creatorvault-backend:v1.0.0

# Update deployment
kubectl set image deployment/creatorvault-backend \
  backend=registry.example.com/creatorvault-backend:v1.0.0 \
  -n creatorvault
```

#### 2. Registry Authentication Failed

**Symptoms in events:**
```
Failed to pull image: unauthorized: authentication required
```

**Solution:**
```bash
# Create image pull secret
kubectl create secret docker-registry regcred \
  --docker-server=registry.example.com \
  --docker-username=your-username \
  --docker-password=your-password \
  --docker-email=your-email \
  -n creatorvault

# Update deployment to use secret
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set imagePullSecrets[0].name=regcred
```

### Issue: Pods Failing Health Checks

**Symptoms:**
```bash
$ kubectl get pods -n creatorvault
NAME                                   READY   STATUS    RESTARTS   AGE
creatorvault-backend-7d8f9c-xyz        0/1     Running   3          5m
```

**Diagnosis:**

```bash
# Check probe status
kubectl describe pod creatorvault-backend-7d8f9c-xyz -n creatorvault | grep -A 10 "Liveness\|Readiness"

# Check logs for health endpoint errors
kubectl logs creatorvault-backend-7d8f9c-xyz -n creatorvault | grep health
```

**Common Causes:**

#### 1. Health Endpoint Not Responding

**Solution:**
```bash
# Test health endpoint manually
kubectl exec -n creatorvault creatorvault-backend-7d8f9c-xyz -- \
  curl -f http://localhost:8000/health

# If endpoint doesn't exist, add it to application
# If endpoint is slow, increase probe timeout
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set livenessProbe.timeoutSeconds=10 \
  --set readinessProbe.timeoutSeconds=10
```

#### 2. Application Takes Too Long to Start

**Solution:**
```bash
# Increase startup probe failure threshold
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set startupProbe.failureThreshold=60 \
  --set startupProbe.periodSeconds=10
```

## Service Issues

### Issue: Service Has No Endpoints

**Symptoms:**
```bash
$ kubectl get endpoints creatorvault-backend -n creatorvault
NAME                   ENDPOINTS   AGE
creatorvault-backend   <none>      5m
```

**Diagnosis:**

```bash
# Check if pods are running
kubectl get pods -n creatorvault -l app.kubernetes.io/name=creatorvault-backend

# Check service selector
kubectl get service creatorvault-backend -n creatorvault -o yaml | grep -A 5 selector

# Check pod labels
kubectl get pods -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --show-labels
```

**Solution:**

```bash
# Ensure service selector matches pod labels
# If mismatch, update service or deployment labels

# Check if pods are ready
kubectl get pods -n creatorvault -l app.kubernetes.io/name=creatorvault-backend

# If pods not ready, fix health check issues first
```

### Issue: LoadBalancer External IP Pending

**Symptoms:**
```bash
$ kubectl get svc creatorvault-frontend -n creatorvault
NAME                   TYPE           EXTERNAL-IP   PORT(S)        AGE
creatorvault-frontend  LoadBalancer   <pending>     3000:30123/TCP 5m
```

**Solution:**

**For Minikube:**
```bash
# Start minikube tunnel (requires sudo)
minikube tunnel

# In another terminal, check external IP
kubectl get svc creatorvault-frontend -n creatorvault
```

**For Cloud:**
```bash
# Wait a few minutes for cloud provider to provision load balancer
# Check cloud provider console for load balancer status

# If still pending after 10 minutes, check events
kubectl describe svc creatorvault-frontend -n creatorvault

# Verify cluster has permission to create load balancers
# GKE: Check IAM roles
# EKS: Check AWS Load Balancer Controller
# AKS: Check Azure permissions
```

## Networking Issues

### Issue: Frontend Cannot Reach Backend

**Symptoms:**
- Frontend shows API connection errors
- Network timeouts
- CORS errors in browser console

**Diagnosis:**

```bash
# Test connectivity from frontend to backend
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -v http://creatorvault-backend:8000/health

# Check DNS resolution
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  nslookup creatorvault-backend

# Check backend service endpoints
kubectl get endpoints creatorvault-backend -n creatorvault
```

**Common Causes:**

#### 1. Wrong Service Name

**Solution:**
```bash
# Verify API URL in frontend ConfigMap
kubectl get configmap creatorvault-frontend-config -n creatorvault -o yaml

# Should be: http://creatorvault-backend.creatorvault.svc.cluster.local:8000
# Or short form: http://creatorvault-backend:8000

# Update ConfigMap if needed
kubectl edit configmap creatorvault-frontend-config -n creatorvault

# Restart frontend pods
kubectl rollout restart deployment/creatorvault-frontend -n creatorvault
```

#### 2. CORS Configuration

**Solution:**
```bash
# Check backend CORS configuration
kubectl get configmap creatorvault-backend-config -n creatorvault -o yaml | grep ALLOWED_ORIGINS

# Update to include frontend origin
kubectl edit configmap creatorvault-backend-config -n creatorvault

# Add both internal and external origins:
# ALLOWED_ORIGINS: "http://creatorvault-frontend:3000,http://<external-ip>:3000"

# Restart backend pods
kubectl rollout restart deployment/creatorvault-backend -n creatorvault
```

#### 3. Network Policy Blocking Traffic

**Solution:**
```bash
# Check network policies
kubectl get networkpolicy -n creatorvault

# Describe network policy
kubectl describe networkpolicy <policy-name> -n creatorvault

# Temporarily disable network policy for testing
kubectl delete networkpolicy <policy-name> -n creatorvault

# If that fixes it, update network policy to allow traffic
```

## Resource Issues

### Issue: OOMKilled (Out of Memory)

**Symptoms:**
```bash
$ kubectl describe pod creatorvault-backend-xyz -n creatorvault
Last State:     Terminated
  Reason:       OOMKilled
  Exit Code:    137
```

**Solution:**

```bash
# Check current memory limit
kubectl get deployment creatorvault-backend -n creatorvault -o yaml | grep -A 5 resources

# Increase memory limit
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set resources.limits.memory=2Gi \
  --set resources.requests.memory=1Gi

# Monitor memory usage
kubectl top pods -n creatorvault -l app.kubernetes.io/name=creatorvault-backend

# Investigate memory leak if usage keeps growing
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend | grep -i memory
```

### Issue: CPU Throttling

**Symptoms:**
- Slow response times
- High CPU usage
- Application timeouts

**Solution:**

```bash
# Check CPU usage
kubectl top pods -n creatorvault

# Increase CPU limit
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values \
  --set resources.limits.cpu=2000m \
  --set resources.requests.cpu=500m

# Enable horizontal pod autoscaling
kubectl autoscale deployment creatorvault-backend -n creatorvault \
  --min=3 --max=10 --cpu-percent=70
```

## Configuration Issues

### Issue: ConfigMap Changes Not Applied

**Symptoms:**
- Updated ConfigMap but pods still use old values

**Solution:**

```bash
# ConfigMaps are not automatically reloaded
# Must restart pods to pick up changes

# Option 1: Restart deployment
kubectl rollout restart deployment/creatorvault-backend -n creatorvault

# Option 2: Delete pods (they'll be recreated)
kubectl delete pods -n creatorvault -l app.kubernetes.io/name=creatorvault-backend

# Option 3: Use Helm upgrade (triggers rollout)
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --reuse-values
```

### Issue: Secret Not Found

**Symptoms:**
```
Error: secret "creatorvault-backend-secret" not found
```

**Solution:**

```bash
# Check if secret exists
kubectl get secret creatorvault-backend-secret -n creatorvault

# If not, create it
kubectl create secret generic creatorvault-backend-secret \
  --from-literal=database-url="postgresql+psycopg://..." \
  --from-literal=better-auth-secret="$(openssl rand -base64 32)" \
  -n creatorvault

# Verify secret
kubectl get secret creatorvault-backend-secret -n creatorvault -o yaml
```

## Database Issues

### Issue: Database Connection Timeout

**Symptoms in logs:**
```
psycopg.OperationalError: connection timeout
```

**Solution:**

```bash
# Test database connectivity
kubectl exec -n creatorvault deployment/creatorvault-backend -- \
  ping -c 3 <database-host>

# Check DATABASE_URL format
# Correct: postgresql+psycopg://user:pass@host:5432/db?sslmode=require

# Verify database is accessible from cluster
# For Neon, ensure IP is whitelisted

# Increase connection timeout in application
# Or update DATABASE_URL with timeout parameter:
# postgresql+psycopg://...?connect_timeout=30
```

### Issue: Too Many Database Connections

**Symptoms in logs:**
```
FATAL: remaining connection slots are reserved
FATAL: sorry, too many clients already
```

**Solution:**

```bash
# Check connection pool configuration
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend | grep pool

# Reduce pool size per pod
# Update backend code or environment variable:
# DB_POOL_SIZE=5
# DB_MAX_OVERFLOW=10

# Or reduce number of replicas
kubectl scale deployment/creatorvault-backend -n creatorvault --replicas=2

# For Neon, use connection pooling (PgBouncer)
# Update DATABASE_URL to use pooler endpoint
```

## Image Issues

### Issue: Image Build Fails

**Symptoms:**
```
ERROR [stage-0 5/8] RUN pip install -r requirements.txt
```

**Solution:**

See [Docker Troubleshooting Patterns](./contracts/DOCKER_TROUBLESHOOTING_PATTERNS.md)

## Helm Issues

### Issue: Helm Install Fails

**Symptoms:**
```
Error: INSTALLATION FAILED: unable to build kubernetes objects
```

**Diagnosis:**

```bash
# Validate chart
helm lint ./k8s/helm/creatorvault-backend

# Dry-run to see what would be created
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --dry-run --debug

# Check for YAML syntax errors
```

**Solution:**

```bash
# Fix YAML syntax errors in templates
# Ensure all required values are provided

# Try installation again
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml
```

### Issue: Helm Upgrade Fails

**Symptoms:**
```
Error: UPGRADE FAILED: another operation (install/upgrade/rollback) is in progress
```

**Solution:**

```bash
# Check release status
helm status creatorvault-backend -n creatorvault

# If stuck, rollback
helm rollback creatorvault-backend -n creatorvault

# Or delete and reinstall
helm uninstall creatorvault-backend -n creatorvault
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml
```

## Performance Issues

### Issue: Slow Response Times

**Diagnosis:**

```bash
# Check pod resource usage
kubectl top pods -n creatorvault

# Check pod logs for slow queries
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend | grep -i slow

# Test response time
time kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl http://creatorvault-backend:8000/health
```

**Solutions:**

1. **Increase resources**
2. **Enable caching**
3. **Optimize database queries**
4. **Enable horizontal pod autoscaling**
5. **Use CDN for static assets**

## Getting Help

### AI-Assisted Troubleshooting

Use AI tools for faster diagnosis:

```bash
# kubectl-ai for quick commands
kubectl ai "why is my backend pod crashing?"

# Kagent for comprehensive analysis
kagent diagnose pod creatorvault-backend-xyz

# Docker AI for container issues
# Paste Dockerfile and error to Docker AI
```

See [AI-Assisted Troubleshooting](./contracts/AI_ASSISTED_TROUBLESHOOTING.md)

### Community Resources

- [Kubernetes Slack](https://kubernetes.slack.com/)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/kubernetes)
- [Kubernetes GitHub Issues](https://github.com/kubernetes/kubernetes/issues)

### Escalation

If issues persist:

1. Gather diagnostic information
2. Check application logs
3. Review recent changes
4. Consult team/senior engineers
5. Open support ticket (if using managed Kubernetes)

## Diagnostic Information Checklist

When reporting issues, include:

```bash
# Cluster info
kubectl version
kubectl get nodes

# Namespace resources
kubectl get all -n creatorvault

# Pod details
kubectl describe pod <pod-name> -n creatorvault
kubectl logs <pod-name> -n creatorvault --previous

# Events
kubectl get events -n creatorvault --sort-by='.lastTimestamp'

# Helm release
helm list -n creatorvault
helm status <release-name> -n creatorvault

# Resource usage
kubectl top pods -n creatorvault
kubectl top nodes
```
