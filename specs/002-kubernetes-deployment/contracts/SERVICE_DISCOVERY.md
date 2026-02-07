# Service Discovery and Networking

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Configure service networking for frontend-backend communication and external access

## Overview

Kubernetes provides built-in service discovery through DNS, allowing pods to communicate with each other using service names instead of IP addresses. This document explains how CreatorVault services discover and communicate with each other.

## Kubernetes Service Discovery

### DNS-Based Service Discovery

Kubernetes automatically creates DNS records for services. Pods can resolve service names to cluster IPs.

**DNS Format:**
```
<service-name>.<namespace>.svc.cluster.local
```

**Example:**
```
creatorvault-backend.creatorvault.svc.cluster.local
```

### Service Types

| Type | Use Case | Accessibility |
|------|----------|---------------|
| **ClusterIP** | Internal communication | Only within cluster |
| **NodePort** | External access via node IP | Outside cluster via node IP:port |
| **LoadBalancer** | External access via load balancer | Outside cluster via external IP |
| **ExternalName** | Map to external DNS name | CNAME to external service |

## CreatorVault Service Architecture

### Backend Service (ClusterIP)

**Purpose**: Internal API service for frontend communication

**Configuration:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: creatorvault-backend
  namespace: creatorvault
spec:
  type: ClusterIP
  ports:
    - port: 8000
      targetPort: 8000
      protocol: TCP
      name: http
  selector:
    app.kubernetes.io/name: creatorvault-backend
```

**DNS Names:**
- Short form (within namespace): `creatorvault-backend`
- Fully qualified: `creatorvault-backend.creatorvault.svc.cluster.local`
- With port: `creatorvault-backend.creatorvault.svc.cluster.local:8000`

**Accessibility:**
- ✅ From frontend pods in same namespace
- ✅ From any pod in cluster (using FQDN)
- ❌ From outside cluster (ClusterIP is internal only)

### Frontend Service (LoadBalancer)

**Purpose**: External access to web application

**Configuration:**
```yaml
apiVersion: v1
kind: Service
metadata:
  name: creatorvault-frontend
  namespace: creatorvault
spec:
  type: LoadBalancer
  ports:
    - port: 3000
      targetPort: 3000
      protocol: TCP
      name: http
  selector:
    app.kubernetes.io/name: creatorvault-frontend
```

**DNS Names:**
- Short form (within namespace): `creatorvault-frontend`
- Fully qualified: `creatorvault-frontend.creatorvault.svc.cluster.local`

**Accessibility:**
- ✅ From any pod in cluster
- ✅ From outside cluster via LoadBalancer IP
- ⚠️ Minikube requires `minikube tunnel` for LoadBalancer

## Frontend-Backend Communication

### Configuration

**Frontend ConfigMap:**
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: creatorvault-frontend-config
data:
  NEXT_PUBLIC_API_URL: "http://creatorvault-backend.creatorvault.svc.cluster.local:8000"
  BETTER_AUTH_URL: "http://creatorvault-backend.creatorvault.svc.cluster.local:8000"
```

**Backend ConfigMap (CORS):**
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: creatorvault-backend-config
data:
  ALLOWED_ORIGINS: "http://creatorvault-frontend.creatorvault.svc.cluster.local:3000"
```

### Communication Flow

```
User Browser
    ↓ (HTTP)
LoadBalancer IP:3000
    ↓
Frontend Service (LoadBalancer)
    ↓
Frontend Pod
    ↓ (HTTP - Server-side)
Backend Service (ClusterIP)
    ↓
Backend Pod
    ↓ (PostgreSQL)
External Neon Database
```

### CORS Configuration

**Why CORS is needed:**
- Browser makes requests from user's machine to backend
- Browser enforces same-origin policy
- Backend must explicitly allow frontend origin

**Backend CORS Setup:**
```python
# main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,  # From ConfigMap
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Important:**
- For production, set specific origins (not `*`)
- Include both internal DNS name and external domain
- Example: `"https://app.example.com,http://creatorvault-frontend.creatorvault.svc.cluster.local:3000"`

## External Access

### Minikube (Development)

**LoadBalancer Service:**

Minikube doesn't have a built-in load balancer. Use `minikube tunnel`:

```bash
# Terminal 1: Start tunnel (requires sudo)
minikube tunnel

# Terminal 2: Get external IP
kubectl get svc creatorvault-frontend -n creatorvault

# Access application
curl http://<EXTERNAL-IP>:3000
```

**Alternative: NodePort Service:**

For simpler local testing without tunnel:

```yaml
service:
  type: NodePort
  port: 3000
```

```bash
# Get NodePort
export NODE_PORT=$(kubectl get svc creatorvault-frontend -n creatorvault -o jsonpath='{.spec.ports[0].nodePort}')

# Get Minikube IP
export MINIKUBE_IP=$(minikube ip)

# Access application
curl http://$MINIKUBE_IP:$NODE_PORT
```

### Production (Cloud)

**LoadBalancer Service:**

Cloud providers automatically provision load balancers:

```bash
# Get external IP (may take a few minutes)
kubectl get svc creatorvault-frontend -n creatorvault --watch

# Once EXTERNAL-IP is assigned
export EXTERNAL_IP=$(kubectl get svc creatorvault-frontend -n creatorvault -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Access application
curl http://$EXTERNAL_IP:3000
```

**Ingress (Recommended for Production):**

Use Ingress for advanced routing, SSL/TLS, and multiple services:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: creatorvault-ingress
  namespace: creatorvault
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - app.example.com
    secretName: creatorvault-tls
  rules:
  - host: app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: creatorvault-frontend
            port:
              number: 3000
```

## Network Policies

**Purpose**: Control traffic flow between pods for security

### Backend Network Policy

**Allow traffic only from frontend:**

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: creatorvault-backend
  namespace: creatorvault
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: creatorvault-backend
  policyTypes:
    - Ingress
    - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app.kubernetes.io/name: creatorvault-frontend
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 5432  # PostgreSQL
```

### Frontend Network Policy

**Allow traffic from ingress and to backend:**

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: creatorvault-frontend
  namespace: creatorvault
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: creatorvault-frontend
  policyTypes:
    - Ingress
    - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
  egress:
  - to:
    - podSelector:
        matchLabels:
          app.kubernetes.io/name: creatorvault-backend
    ports:
    - protocol: TCP
      port: 8000
```

## Service Discovery Testing

### Test Backend Service Discovery

```bash
# From frontend pod
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -f http://creatorvault-backend:8000/health

# Using FQDN
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -f http://creatorvault-backend.creatorvault.svc.cluster.local:8000/health
```

### Test DNS Resolution

```bash
# Resolve service name to IP
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  nslookup creatorvault-backend

# Check DNS configuration
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  cat /etc/resolv.conf
```

### Test External Access

```bash
# Get LoadBalancer IP
export EXTERNAL_IP=$(kubectl get svc creatorvault-frontend -n creatorvault -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Test frontend
curl http://$EXTERNAL_IP:3000

# Test health endpoint
curl http://$EXTERNAL_IP:3000/api/health
```

## Troubleshooting

### Frontend Cannot Reach Backend

**Symptoms:**
- Frontend shows API connection errors
- Network timeouts

**Debug:**
```bash
# Check if backend service exists
kubectl get svc creatorvault-backend -n creatorvault

# Check backend endpoints
kubectl get endpoints creatorvault-backend -n creatorvault

# Test DNS resolution from frontend
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  nslookup creatorvault-backend

# Test connectivity from frontend
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -v http://creatorvault-backend:8000/health
```

**Solutions:**
- Verify backend pods are running and ready
- Check service selector matches pod labels
- Verify CORS configuration allows frontend origin
- Check network policies aren't blocking traffic

### LoadBalancer External IP Pending

**Symptoms:**
- `kubectl get svc` shows `<pending>` for EXTERNAL-IP

**Minikube:**
```bash
# Start minikube tunnel
minikube tunnel
```

**Cloud:**
- Wait a few minutes for cloud provider to provision load balancer
- Check cloud provider console for load balancer status
- Verify cluster has permission to create load balancers

### CORS Errors

**Symptoms:**
- Browser console shows CORS errors
- Requests blocked by browser

**Debug:**
```bash
# Check backend CORS configuration
kubectl get configmap creatorvault-backend-config -n creatorvault -o yaml | grep ALLOWED_ORIGINS

# Test CORS headers
curl -H "Origin: http://example.com" \
  -H "Access-Control-Request-Method: POST" \
  -X OPTIONS \
  http://$BACKEND_URL/api/v1/ideas
```

**Solutions:**
- Add frontend origin to `ALLOWED_ORIGINS`
- Include both internal DNS name and external domain
- Restart backend pods after configuration change

## Best Practices

1. **Use ClusterIP for internal services** (backend API)
2. **Use LoadBalancer or Ingress for external access** (frontend)
3. **Always use service DNS names** instead of pod IPs
4. **Configure CORS properly** for frontend-backend communication
5. **Use Network Policies** to restrict traffic in production
6. **Test service discovery** before deploying to production
7. **Use Ingress** for production deployments (SSL/TLS, routing)
8. **Monitor service endpoints** to ensure pods are healthy
9. **Use fully qualified DNS names** for cross-namespace communication
10. **Document service dependencies** for troubleshooting

## References

- [Kubernetes Service](https://kubernetes.io/docs/concepts/services-networking/service/)
- [DNS for Services and Pods](https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/)
- [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/)
- [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/)
