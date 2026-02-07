# Environment-Specific Configuration

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Support multiple environments (dev, staging, prod) with different configurations

## Overview

CreatorVault uses Helm values files to manage environment-specific configurations. The same Helm charts can be deployed to different environments with different resource allocations, replica counts, and settings.

## Environment Strategy

### Three-Tier Environment Model

| Environment | Purpose | Characteristics |
|-------------|---------|-----------------|
| **Development** | Local testing, feature development | Relaxed resources, debug logging, single replica |
| **Staging** | Pre-production testing, QA | Production-like, moderate resources, multiple replicas |
| **Production** | Live user traffic | High availability, strict resources, autoscaling |

## Values File Structure

### Base Configuration (values.yaml)

Contains default values that work for most environments:
- Sensible defaults for all settings
- Production-ready security settings
- Moderate resource allocations
- Documentation for all values

### Environment Overrides

**values-dev.yaml**: Development-specific overrides
**values-prod.yaml**: Production-specific overrides

## Frontend Configuration

### Development (values-dev.yaml)

```yaml
replicaCount: 1  # Single replica for local testing

image:
  tag: "dev-latest"
  pullPolicy: Always  # Always pull latest dev image

resources:
  limits:
    cpu: 250m
    memory: 256Mi
  requests:
    cpu: 50m
    memory: 64Mi

autoscaling:
  enabled: false  # No autoscaling in dev

env:
  nodeEnv: development
  apiUrl: "http://creatorvault-backend.creatorvault.svc.cluster.local:8000"

# More relaxed probe timings
livenessProbe:
  initialDelaySeconds: 60
  periodSeconds: 30
  failureThreshold: 5

readinessProbe:
  initialDelaySeconds: 30
  periodSeconds: 10
  failureThreshold: 5

startupProbe:
  periodSeconds: 15
  failureThreshold: 40  # 10 minutes max startup

podDisruptionBudget:
  enabled: false  # Not needed for single replica
```

### Production (values-prod.yaml)

```yaml
replicaCount: 3  # High availability with 3 replicas

image:
  tag: "1.0.0"  # Specific version tag
  pullPolicy: IfNotPresent  # Use cached images

resources:
  limits:
    cpu: 1000m
    memory: 1Gi
  requests:
    cpu: 200m
    memory: 256Mi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 75

env:
  nodeEnv: production
  apiUrl: "https://api.example.com"  # Production API URL

# Stricter probe timings
livenessProbe:
  initialDelaySeconds: 30
  periodSeconds: 10
  failureThreshold: 3

readinessProbe:
  initialDelaySeconds: 10
  periodSeconds: 5
  failureThreshold: 3

startupProbe:
  periodSeconds: 10
  failureThreshold: 30  # 5 minutes max startup

podDisruptionBudget:
  enabled: true
  minAvailable: 2  # Always keep 2 replicas available

networkPolicy:
  enabled: true  # Enable network policies in production

# Production monitoring
podAnnotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "3000"
  prometheus.io/path: "/metrics"
```

## Backend Configuration

### Development (values-dev.yaml)

```yaml
replicaCount: 1

image:
  tag: "dev-latest"
  pullPolicy: Always

resources:
  limits:
    cpu: 500m
    memory: 512Mi
  requests:
    cpu: 100m
    memory: 128Mi

autoscaling:
  enabled: false

env:
  logLevel: "DEBUG"  # Verbose logging for development
  allowedOrigins: "http://localhost:3000,http://creatorvault-frontend.creatorvault.svc.cluster.local:3000"

# Relaxed probe timings
livenessProbe:
  initialDelaySeconds: 60
  periodSeconds: 30
  failureThreshold: 5

readinessProbe:
  initialDelaySeconds: 30
  periodSeconds: 10
  failureThreshold: 5

startupProbe:
  periodSeconds: 15
  failureThreshold: 40

podDisruptionBudget:
  enabled: false

migration:
  enabled: true  # Always run migrations in dev
```

### Production (values-prod.yaml)

```yaml
replicaCount: 3

image:
  tag: "1.0.0"
  pullPolicy: IfNotPresent

resources:
  limits:
    cpu: 2000m
    memory: 2Gi
  requests:
    cpu: 500m
    memory: 512Mi

autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
  targetMemoryUtilizationPercentage: 75

env:
  logLevel: "INFO"  # Production logging level
  allowedOrigins: "https://app.example.com"  # Production frontend URL

# Stricter probe timings
livenessProbe:
  initialDelaySeconds: 30
  periodSeconds: 10
  failureThreshold: 3

readinessProbe:
  initialDelaySeconds: 10
  periodSeconds: 5
  failureThreshold: 3

startupProbe:
  periodSeconds: 10
  failureThreshold: 30

podDisruptionBudget:
  enabled: true
  minAvailable: 2

networkPolicy:
  enabled: true

serviceMonitor:
  enabled: true  # Enable Prometheus monitoring

migration:
  enabled: true

# Production monitoring
podAnnotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "8000"
  prometheus.io/path: "/metrics"
```

## Deployment Commands

### Development Deployment

```bash
# Frontend
helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-dev.yaml \
  --set image.tag=dev-$(git rev-parse --short HEAD)

# Backend
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml \
  --set image.tag=dev-$(git rev-parse --short HEAD)
```

### Production Deployment

```bash
# Frontend
helm upgrade --install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-prod.yaml \
  --set image.tag=v1.0.0 \
  --atomic \
  --timeout 10m

# Backend
helm upgrade --install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-prod.yaml \
  --set image.tag=v1.0.0 \
  --set secrets.databaseUrl="postgresql+psycopg://..." \
  --atomic \
  --timeout 10m
```

## Configuration Differences

### Resource Allocation

| Component | Environment | CPU Limit | Memory Limit | Replicas |
|-----------|-------------|-----------|--------------|----------|
| Frontend | Dev | 250m | 256Mi | 1 |
| Frontend | Prod | 1000m | 1Gi | 3-10 |
| Backend | Dev | 500m | 512Mi | 1 |
| Backend | Prod | 2000m | 2Gi | 3-10 |

### Logging Levels

| Environment | Log Level | Purpose |
|-------------|-----------|---------|
| Development | DEBUG | Verbose logging for troubleshooting |
| Staging | INFO | Standard operational logging |
| Production | INFO/WARNING | Minimal logging for performance |

### Probe Timings

| Environment | Initial Delay | Period | Failure Threshold |
|-------------|---------------|--------|-------------------|
| Development | 60s | 30s | 5 |
| Production | 30s | 10s | 3 |

### High Availability

| Feature | Development | Production |
|---------|-------------|------------|
| Replicas | 1 | 3+ |
| Autoscaling | Disabled | Enabled |
| PodDisruptionBudget | Disabled | Enabled (minAvailable: 2) |
| Network Policies | Disabled | Enabled |

## Secrets Management

### Development

Use kubectl to create secrets directly:

```bash
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault \
  --from-literal=database-url="postgresql+psycopg://dev-user:dev-pass@localhost:5432/dev-db" \
  --from-literal=better-auth-secret="dev-secret-123"
```

### Production

Use external secret management:

```bash
# Option 1: Sealed Secrets
kubeseal --format=yaml < secret.yaml > sealed-secret.yaml
kubectl apply -f sealed-secret.yaml

# Option 2: External Secrets Operator
kubectl apply -f external-secret.yaml

# Option 3: Vault
vault kv put secret/creatorvault/prod/database-url value="..."
```

## Environment Variables

### Development-Specific

```yaml
NODE_ENV: development
LOG_LEVEL: DEBUG
ALLOWED_ORIGINS: "http://localhost:3000,http://creatorvault-frontend.creatorvault.svc.cluster.local:3000"
```

### Production-Specific

```yaml
NODE_ENV: production
LOG_LEVEL: INFO
ALLOWED_ORIGINS: "https://app.example.com"
```

## Best Practices

### 1. Never Commit Secrets

```bash
# .gitignore
values-secrets.yaml
*-secrets.yaml
*.secret.yaml
```

### 2. Use Specific Image Tags in Production

```yaml
# ❌ Bad
image:
  tag: latest

# ✅ Good
image:
  tag: v1.2.3
```

### 3. Always Set Resource Requests and Limits

```yaml
resources:
  limits:
    cpu: 1000m
    memory: 1Gi
  requests:
    cpu: 200m
    memory: 256Mi
```

### 4. Enable Autoscaling in Production

```yaml
autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 10
```

### 5. Use PodDisruptionBudgets for High Availability

```yaml
podDisruptionBudget:
  enabled: true
  minAvailable: 2
```

### 6. Enable Network Policies in Production

```yaml
networkPolicy:
  enabled: true
```

### 7. Use Different Namespaces per Environment

```bash
# Development
kubectl create namespace creatorvault-dev

# Staging
kubectl create namespace creatorvault-staging

# Production
kubectl create namespace creatorvault-prod
```

## Validation

### Verify Configuration

```bash
# Render templates without installing
helm template creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --values ./k8s/helm/creatorvault-frontend/values-prod.yaml

# Dry-run installation
helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-prod.yaml \
  --dry-run --debug
```

### Compare Environments

```bash
# Compare dev vs prod configurations
diff \
  <(helm template creatorvault-frontend ./k8s/helm/creatorvault-frontend --values ./k8s/helm/creatorvault-frontend/values-dev.yaml) \
  <(helm template creatorvault-frontend ./k8s/helm/creatorvault-frontend --values ./k8s/helm/creatorvault-frontend/values-prod.yaml)
```

## Troubleshooting

### Configuration Not Applied

```bash
# Check which values file was used
helm get values creatorvault-frontend -n creatorvault

# Upgrade with new values
helm upgrade creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-prod.yaml \
  --reuse-values=false
```

### Wrong Environment Deployed

```bash
# Check deployment labels
kubectl get deployment creatorvault-frontend -n creatorvault -o yaml | grep -A 5 labels

# Rollback if needed
helm rollback creatorvault-frontend -n creatorvault
```

## References

- [Helm Values Files](https://helm.sh/docs/chart_template_guide/values_files/)
- [Kubernetes Best Practices](https://kubernetes.io/docs/concepts/configuration/overview/)
- [12-Factor App Config](https://12factor.net/config)
