# Deployment Verification Checklist

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Comprehensive checklist to verify CreatorVault deployment is functional and production-ready

## Overview

This checklist ensures all components of the CreatorVault deployment are working correctly. Use this after deploying to any environment (Minikube, staging, production).

## Pre-Deployment Checklist

### Infrastructure Prerequisites

- [ ] Kubernetes cluster is running and accessible
- [ ] kubectl is configured with correct context
- [ ] Helm 3.12+ is installed
- [ ] Namespace exists or will be created
- [ ] Required secrets are prepared (DATABASE_URL, BETTER_AUTH_SECRET)
- [ ] Container images are built and accessible
- [ ] Sufficient cluster resources available (CPU, memory, storage)

### Configuration Review

- [ ] Environment-specific values file exists (values-dev.yaml or values-prod.yaml)
- [ ] Database connection string is correct and accessible
- [ ] CORS origins are properly configured
- [ ] Resource limits are appropriate for environment
- [ ] Image tags are correct (not using :latest in production)
- [ ] Health probe timings are appropriate
- [ ] Replica counts match environment requirements

## Deployment Checklist

### Namespace Setup

```bash
kubectl get namespace creatorvault
```

- [ ] Namespace `creatorvault` exists
- [ ] ResourceQuota is configured
- [ ] LimitRange is configured
- [ ] Labels are applied correctly

### Secrets and ConfigMaps

```bash
kubectl get secrets -n creatorvault
kubectl get configmaps -n creatorvault
```

**Secrets:**
- [ ] `creatorvault-backend-secret` exists
- [ ] Contains `database-url` key
- [ ] Contains `better-auth-secret` key
- [ ] Values are base64 encoded
- [ ] No secrets committed to git

**ConfigMaps:**
- [ ] `creatorvault-backend-config` exists
- [ ] `creatorvault-frontend-config` exists
- [ ] Environment variables are correct
- [ ] API URLs point to correct services

### Helm Releases

```bash
helm list -n creatorvault
```

- [ ] `creatorvault-backend` release deployed
- [ ] `creatorvault-frontend` release deployed
- [ ] Both releases show STATUS: deployed
- [ ] Correct chart versions installed
- [ ] Values files applied correctly

### Pod Status

```bash
kubectl get pods -n creatorvault
```

**Backend Pods:**
- [ ] At least 1 backend pod exists
- [ ] All backend pods show STATUS: Running
- [ ] No pods in CrashLoopBackOff
- [ ] No pods in ImagePullBackOff
- [ ] READY shows 1/1 (or 2/2 if sidecar)
- [ ] RESTARTS count is 0 or low

**Frontend Pods:**
- [ ] At least 1 frontend pod exists
- [ ] All frontend pods show STATUS: Running
- [ ] No pods in CrashLoopBackOff
- [ ] No pods in ImagePullBackOff
- [ ] READY shows 1/1
- [ ] RESTARTS count is 0 or low

### Service Status

```bash
kubectl get svc -n creatorvault
```

**Backend Service:**
- [ ] `creatorvault-backend` service exists
- [ ] TYPE is ClusterIP
- [ ] PORT is 8000
- [ ] Has valid CLUSTER-IP
- [ ] Endpoints are populated

**Frontend Service:**
- [ ] `creatorvault-frontend` service exists
- [ ] TYPE is LoadBalancer (or NodePort for testing)
- [ ] PORT is 3000
- [ ] EXTERNAL-IP is assigned (not <pending>)
- [ ] Endpoints are populated

### Service Endpoints

```bash
kubectl get endpoints -n creatorvault
```

- [ ] `creatorvault-backend` has endpoints
- [ ] `creatorvault-frontend` has endpoints
- [ ] Endpoint IPs match pod IPs
- [ ] Endpoint count matches replica count

## Functional Testing Checklist

### Health Endpoints

**Backend Health:**
```bash
kubectl exec -n creatorvault deployment/creatorvault-backend -- \
  curl -f http://localhost:8000/health
```

- [ ] Returns HTTP 200 OK
- [ ] Response contains `{"status":"ok"}`
- [ ] Response time < 1 second
- [ ] No errors in response

**Frontend Health:**
```bash
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -f http://localhost:3000/api/health
```

- [ ] Returns HTTP 200 OK
- [ ] Response contains status information
- [ ] Response time < 1 second
- [ ] No errors in response

### Service Discovery

**Frontend to Backend Communication:**
```bash
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -f http://creatorvault-backend:8000/health
```

- [ ] Frontend can resolve backend DNS name
- [ ] Frontend can connect to backend service
- [ ] Backend responds to frontend requests
- [ ] No network policy blocking traffic

**DNS Resolution:**
```bash
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  nslookup creatorvault-backend
```

- [ ] DNS resolves to valid IP
- [ ] IP matches backend service CLUSTER-IP
- [ ] No DNS resolution errors

### Database Connectivity

**Backend Database Connection:**
```bash
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --tail=50 | grep -i database
```

- [ ] Backend connects to database successfully
- [ ] No connection errors in logs
- [ ] Database migrations ran successfully
- [ ] Connection pool is healthy

**Database Migration:**
```bash
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend -c init-migration
```

- [ ] Init container completed successfully
- [ ] Migrations applied without errors
- [ ] Database schema is up to date

### External Access

**Frontend External Access:**
```bash
export EXTERNAL_IP=$(kubectl get svc creatorvault-frontend -n creatorvault -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
curl -I http://$EXTERNAL_IP:3000
```

- [ ] LoadBalancer IP is assigned
- [ ] Frontend is accessible from outside cluster
- [ ] Returns HTTP 200 or 3xx
- [ ] No connection timeouts

**Browser Access:**
- [ ] Open http://<EXTERNAL-IP>:3000 in browser
- [ ] Page loads without errors
- [ ] No console errors in browser DevTools
- [ ] Static assets load correctly
- [ ] Styling renders properly

### API Endpoints

**Backend API Documentation:**
```bash
curl http://<EXTERNAL-IP>:8000/docs
# Or via port-forward:
kubectl port-forward svc/creatorvault-backend -n creatorvault 8000:8000
curl http://localhost:8000/docs
```

- [ ] API documentation is accessible
- [ ] Swagger UI loads correctly
- [ ] All endpoints are documented
- [ ] Can test endpoints via Swagger UI

**Health Check Endpoint:**
```bash
curl http://localhost:8000/health
```

- [ ] Returns `{"status":"ok"}`
- [ ] Response time < 500ms
- [ ] Includes timestamp and version

### Authentication Flow

**User Registration:**
- [ ] Can access registration page
- [ ] Can submit registration form
- [ ] User is created in database
- [ ] Receives JWT token
- [ ] Token is stored correctly

**User Login:**
- [ ] Can access login page
- [ ] Can submit login credentials
- [ ] Authentication succeeds
- [ ] JWT token is issued
- [ ] Token is validated by backend

**JWT Verification:**
- [ ] Frontend sends JWT in Authorization header
- [ ] Backend validates JWT signature
- [ ] Backend extracts user information
- [ ] Protected routes require authentication
- [ ] Invalid tokens are rejected

### Application Features

**Content Ideas Management:**
- [ ] Can create new idea
- [ ] Can view idea list
- [ ] Can edit existing idea
- [ ] Can delete idea
- [ ] Ideas persist in database

**Chatbot Functionality:**
- [ ] Chatbot interface loads
- [ ] Can send messages
- [ ] Receives responses
- [ ] Streaming works correctly
- [ ] Chat history persists

## Monitoring and Observability Checklist

### Pod Logs

**Backend Logs:**
```bash
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --tail=100
```

- [ ] Logs are being generated
- [ ] No ERROR level messages
- [ ] No stack traces
- [ ] Structured logging format
- [ ] Timestamps are correct

**Frontend Logs:**
```bash
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-frontend --tail=100
```

- [ ] Logs are being generated
- [ ] No error messages
- [ ] Request logs are present
- [ ] No build errors

### Events

```bash
kubectl get events -n creatorvault --sort-by='.lastTimestamp'
```

- [ ] No Warning events
- [ ] No Error events
- [ ] No FailedScheduling events
- [ ] No ImagePullBackOff events
- [ ] No CrashLoopBackOff events

### Resource Usage

```bash
kubectl top pods -n creatorvault
```

**Backend Resources:**
- [ ] CPU usage < 80% of limit
- [ ] Memory usage < 80% of limit
- [ ] No OOMKilled events
- [ ] Resource requests are appropriate

**Frontend Resources:**
- [ ] CPU usage < 80% of limit
- [ ] Memory usage < 80% of limit
- [ ] No OOMKilled events
- [ ] Resource requests are appropriate

### Health Probes

**Liveness Probes:**
```bash
kubectl describe pod -n creatorvault -l app.kubernetes.io/name=creatorvault-backend | grep -A 5 "Liveness"
```

- [ ] Liveness probes are configured
- [ ] Probes are passing
- [ ] No probe failures in events
- [ ] Timing is appropriate

**Readiness Probes:**
```bash
kubectl describe pod -n creatorvault -l app.kubernetes.io/name=creatorvault-backend | grep -A 5 "Readiness"
```

- [ ] Readiness probes are configured
- [ ] Probes are passing
- [ ] Pods marked as Ready
- [ ] Traffic is being routed

**Startup Probes:**
```bash
kubectl describe pod -n creatorvault -l app.kubernetes.io/name=creatorvault-backend | grep -A 5 "Startup"
```

- [ ] Startup probes are configured
- [ ] Probes passed during startup
- [ ] Startup time is reasonable
- [ ] No premature restarts

## High Availability Checklist (Production Only)

### Replica Count

- [ ] Backend has 3+ replicas
- [ ] Frontend has 3+ replicas
- [ ] Replicas are distributed across nodes
- [ ] All replicas are healthy

### Autoscaling

```bash
kubectl get hpa -n creatorvault
```

- [ ] HorizontalPodAutoscaler is configured
- [ ] Metrics are being collected
- [ ] Scaling thresholds are appropriate
- [ ] Can scale up under load
- [ ] Can scale down when idle

### Pod Disruption Budget

```bash
kubectl get pdb -n creatorvault
```

- [ ] PodDisruptionBudget exists for backend
- [ ] PodDisruptionBudget exists for frontend
- [ ] minAvailable is set correctly
- [ ] Allows for rolling updates

### Rolling Updates

```bash
kubectl rollout status deployment/creatorvault-backend -n creatorvault
```

- [ ] Can perform rolling update
- [ ] Zero downtime during update
- [ ] Old pods terminate gracefully
- [ ] New pods start successfully
- [ ] Can rollback if needed

## Security Checklist

### Secrets Management

- [ ] Secrets are not in git
- [ ] Secrets are base64 encoded
- [ ] Secrets have restricted RBAC
- [ ] Secrets are rotated regularly
- [ ] No secrets in logs

### Network Policies

```bash
kubectl get networkpolicy -n creatorvault
```

- [ ] Network policies are configured (production)
- [ ] Backend only accepts traffic from frontend
- [ ] Frontend only accepts traffic from ingress
- [ ] Egress is restricted appropriately

### Security Context

```bash
kubectl get pod -n creatorvault -o yaml | grep -A 10 securityContext
```

- [ ] Pods run as non-root user
- [ ] Read-only root filesystem (where possible)
- [ ] Capabilities are dropped
- [ ] No privileged containers

### Image Security

- [ ] Images are from trusted registries
- [ ] Images have specific tags (not :latest)
- [ ] Images are scanned for vulnerabilities
- [ ] No critical vulnerabilities

## Performance Checklist

### Response Times

- [ ] Frontend loads in < 3 seconds
- [ ] API responses in < 500ms
- [ ] Database queries in < 100ms
- [ ] Health checks in < 100ms

### Throughput

- [ ] Can handle expected concurrent users
- [ ] No rate limiting errors
- [ ] Connection pool is sized correctly
- [ ] No connection timeouts

### Resource Efficiency

- [ ] CPU usage is stable
- [ ] Memory usage is stable
- [ ] No memory leaks
- [ ] Disk usage is within limits

## Rollback Checklist

### Helm Rollback

```bash
helm history creatorvault-backend -n creatorvault
```

- [ ] Can view deployment history
- [ ] Can rollback to previous version
- [ ] Rollback completes successfully
- [ ] Application works after rollback

### Disaster Recovery

- [ ] Database backups are configured
- [ ] Can restore from backup
- [ ] Secrets are backed up securely
- [ ] Deployment manifests are in git

## Documentation Checklist

- [ ] Deployment guide is up to date
- [ ] Troubleshooting guide is available
- [ ] Architecture diagrams are current
- [ ] Runbooks are documented
- [ ] Contact information is current

## Sign-Off

### Development Environment

- [ ] All checks passed
- [ ] Application is functional
- [ ] Ready for testing

**Verified by:** ________________
**Date:** ________________

### Staging Environment

- [ ] All checks passed
- [ ] Load testing completed
- [ ] Security scan passed
- [ ] Ready for production

**Verified by:** ________________
**Date:** ________________

### Production Environment

- [ ] All checks passed
- [ ] High availability verified
- [ ] Monitoring configured
- [ ] On-call team notified
- [ ] Ready for traffic

**Verified by:** ________________
**Date:** ________________

## Automated Verification

Use the provided verification script:

```bash
./scripts/k8s/verify-deployment.sh creatorvault
```

This script automatically checks:
- Namespace existence
- Pod status
- Service status
- ConfigMaps and Secrets
- Health endpoints
- Log errors
- Resource usage

## Troubleshooting

If any checks fail, refer to:
- [Troubleshooting Guide](../TROUBLESHOOTING.md)
- [Minikube Setup Guide](./MINIKUBE_SETUP.md)
- [Health Probes Documentation](./HEALTH_PROBES.md)
- [Service Discovery Documentation](./SERVICE_DISCOVERY.md)

## References

- [Kubernetes Best Practices](https://kubernetes.io/docs/concepts/configuration/overview/)
- [Production Readiness Checklist](https://kubernetes.io/docs/concepts/cluster-administration/manage-deployment/)
- [Helm Best Practices](https://helm.sh/docs/chart_best_practices/)
