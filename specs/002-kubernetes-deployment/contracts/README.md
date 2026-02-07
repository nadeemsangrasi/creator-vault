# CreatorVault Kubernetes Deployment Guide

This directory contains production-ready Helm charts for deploying CreatorVault to Kubernetes.

## Overview

CreatorVault is deployed as a microservices architecture with two main components:

- **Frontend**: Next.js 16 application serving the user interface
- **Backend**: FastAPI application providing the REST API and business logic

## Directory Structure

```
contracts/
├── namespace.yaml              # Namespace definitions with resource quotas
├── frontend/                   # Frontend Helm chart
│   ├── Chart.yaml             # Chart metadata
│   ├── values.yaml            # Default values
│   ├── values-dev.yaml        # Development overrides
│   ├── values-prod.yaml       # Production overrides
│   ├── README.md              # Frontend chart documentation
│   └── templates/             # Kubernetes manifests
│       ├── _helpers.tpl       # Template helpers
│       ├── deployment.yaml    # Deployment configuration
│       ├── service.yaml       # Service configuration
│       ├── ingress.yaml       # Ingress configuration
│       ├── configmap.yaml     # ConfigMap for environment variables
│       ├── hpa.yaml           # Horizontal Pod Autoscaler
│       ├── serviceaccount.yaml
│       ├── poddisruptionbudget.yaml
│       ├── networkpolicy.yaml
│       └── NOTES.txt          # Post-installation notes
└── backend/                    # Backend Helm chart
    ├── Chart.yaml             # Chart metadata
    ├── values.yaml            # Default values
    ├── values-dev.yaml        # Development overrides
    ├── values-prod.yaml       # Production overrides
    ├── README.md              # Backend chart documentation
    └── templates/             # Kubernetes manifests
        ├── _helpers.tpl       # Template helpers
        ├── deployment.yaml    # Deployment with init container for migrations
        ├── service.yaml       # Service configuration
        ├── ingress.yaml       # Ingress configuration
        ├── configmap.yaml     # ConfigMap for environment variables
        ├── secret.yaml        # Secret for sensitive data
        ├── hpa.yaml           # Horizontal Pod Autoscaler
        ├── serviceaccount.yaml
        ├── poddisruptionbudget.yaml
        ├── networkpolicy.yaml
        ├── servicemonitor.yaml # Prometheus ServiceMonitor
        └── NOTES.txt          # Post-installation notes
```

## Prerequisites

### Required Tools

- **kubectl** 1.27+
- **Helm** 3.0+
- **Kubernetes cluster** 1.27+ (EKS, GKE, AKS, or self-hosted)

### Required Cluster Components

- **Ingress Controller**: nginx-ingress (recommended)
- **Cert Manager**: For automatic TLS certificate management
- **Metrics Server**: For HPA functionality
- **Storage Class**: For persistent volumes (if needed)

### Optional Components

- **Prometheus Operator**: For monitoring (ServiceMonitor support)
- **External Secrets Operator**: For secret management
- **Sealed Secrets**: For encrypted secrets in Git

## Quick Start

### 1. Install Prerequisites

```bash
# Install nginx-ingress
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace

# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Install metrics-server (if not already installed)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

### 2. Create Namespaces

```bash
kubectl apply -f namespace.yaml
```

This creates three namespaces with resource quotas:
- `creatorvault-dev` - Development environment
- `creatorvault-staging` - Staging environment
- `creatorvault-prod` - Production environment

### 3. Configure Secrets (Production)

**IMPORTANT**: Never commit secrets to version control!

```bash
# Create backend secrets
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault-prod \
  --from-literal=database-password='CHANGE_ME' \
  --from-literal=jwt-secret-key='CHANGE_ME_RANDOM_STRING' \
  --from-literal=jwt-algorithm='HS256' \
  --from-literal=access-token-expire-minutes='30' \
  --from-literal=refresh-token-expire-days='7' \
  --from-literal=better-auth-secret='CHANGE_ME_RANDOM_STRING' \
  --from-literal=encryption-key='CHANGE_ME_32_CHAR_STRING'
```

### 4. Deploy Backend

```bash
# Development
helm install creatorvault-backend ./backend \
  --namespace creatorvault-dev \
  --values ./backend/values-dev.yaml \
  --set image.tag=dev-latest

# Production
helm install creatorvault-backend ./backend \
  --namespace creatorvault-prod \
  --values ./backend/values-prod.yaml \
  --set image.tag=v1.0.0 \
  --set database.host=your-neon-db-host.neon.tech
```

### 5. Deploy Frontend

```bash
# Development
helm install creatorvault-frontend ./frontend \
  --namespace creatorvault-dev \
  --values ./frontend/values-dev.yaml \
  --set image.tag=dev-latest

# Production
helm install creatorvault-frontend ./frontend \
  --namespace creatorvault-prod \
  --values ./frontend/values-prod.yaml \
  --set image.tag=v1.0.0
```

## Deployment Workflows

### Development Deployment

```bash
# 1. Create namespace
kubectl apply -f namespace.yaml

# 2. Deploy backend (with auto-migrations)
helm install creatorvault-backend ./backend \
  --namespace creatorvault-dev \
  --values ./backend/values-dev.yaml \
  --set image.tag=dev-$(git rev-parse --short HEAD)

# 3. Wait for backend to be ready
kubectl wait --for=condition=available --timeout=300s \
  deployment/creatorvault-backend -n creatorvault-dev

# 4. Deploy frontend
helm install creatorvault-frontend ./frontend \
  --namespace creatorvault-dev \
  --values ./frontend/values-dev.yaml \
  --set image.tag=dev-$(git rev-parse --short HEAD)

# 5. Verify deployment
kubectl get pods -n creatorvault-dev
```

### Production Deployment

```bash
# 1. Ensure namespaces exist
kubectl apply -f namespace.yaml

# 2. Create/update secrets (use external secret management in production)
# See "Secret Management" section below

# 3. Deploy backend with specific version
helm upgrade --install creatorvault-backend ./backend \
  --namespace creatorvault-prod \
  --values ./backend/values-prod.yaml \
  --set image.tag=v1.0.0 \
  --set database.host=your-production-db.neon.tech \
  --atomic \
  --timeout 10m

# 4. Verify backend health
kubectl rollout status deployment/creatorvault-backend -n creatorvault-prod

# 5. Deploy frontend
helm upgrade --install creatorvault-frontend ./frontend \
  --namespace creatorvault-prod \
  --values ./frontend/values-prod.yaml \
  --set image.tag=v1.0.0 \
  --atomic \
  --timeout 10m

# 6. Verify frontend health
kubectl rollout status deployment/creatorvault-frontend -n creatorvault-prod
```

## Configuration Management

### Environment-Specific Values

Each chart includes three value files:

1. **values.yaml**: Default values (base configuration)
2. **values-dev.yaml**: Development overrides (relaxed resources, debug enabled)
3. **values-prod.yaml**: Production overrides (high availability, strict security)

### Customizing Values

Create custom values files for your environment:

```yaml
# custom-values.yaml
image:
  tag: v1.2.3

ingress:
  hosts:
    - host: app.example.com
      paths:
        - path: /
          pathType: Prefix

resources:
  limits:
    cpu: 2000m
    memory: 2Gi
```

Deploy with custom values:

```bash
helm install creatorvault-backend ./backend \
  --namespace creatorvault-prod \
  --values ./backend/values-prod.yaml \
  --values custom-values.yaml
```

## Secret Management

### Development (Simple Secrets)

For development, use kubectl to create secrets directly:

```bash
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault-dev \
  --from-literal=database-password='dev-password'
```

### Production (Sealed Secrets)

For production, use Sealed Secrets to encrypt secrets in Git:

```bash
# 1. Install sealed-secrets controller
kubectl apply -f https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.24.0/controller.yaml

# 2. Create secret manifest
cat <<EOF > secret.yaml
apiVersion: v1
kind: Secret
metadata:
  name: creatorvault-backend-secret
  namespace: creatorvault-prod
type: Opaque
stringData:
  database-password: "your-secure-password"
  jwt-secret-key: "your-jwt-secret"
EOF

# 3. Seal the secret
kubeseal --format=yaml < secret.yaml > sealed-secret.yaml

# 4. Commit sealed-secret.yaml to Git (safe to commit)
git add sealed-secret.yaml
git commit -m "Add sealed secrets for production"

# 5. Apply sealed secret
kubectl apply -f sealed-secret.yaml
```

### Production (External Secrets Operator)

For integration with external secret stores (AWS Secrets Manager, Vault, etc.):

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: creatorvault-backend-secret
  namespace: creatorvault-prod
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: creatorvault-backend-secret
  data:
  - secretKey: database-password
    remoteRef:
      key: creatorvault/prod/database
      property: password
```

## Database Migrations

### Automatic Migrations (Default)

The backend chart includes an init container that automatically runs Alembic migrations:

```yaml
migration:
  enabled: true
  command:
    - "alembic"
    - "upgrade"
    - "head"
```

### Manual Migrations

To run migrations manually:

```bash
# Disable automatic migrations
helm upgrade creatorvault-backend ./backend \
  --namespace creatorvault-prod \
  --reuse-values \
  --set migration.enabled=false

# Run migration manually
POD=$(kubectl get pod -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend -o jsonpath='{.items[0].metadata.name}')
kubectl exec -it -n creatorvault-prod $POD -- alembic upgrade head
```

### Migration Rollback

```bash
# Rollback one migration
kubectl exec -it -n creatorvault-prod $POD -- alembic downgrade -1

# Rollback to specific version
kubectl exec -it -n creatorvault-prod $POD -- alembic downgrade abc123
```

## Monitoring and Observability

### Health Checks

Both charts include comprehensive health probes:

```bash
# Check backend health
kubectl exec -n creatorvault-prod deployment/creatorvault-backend -- curl -f http://localhost:8000/health

# Check frontend health
kubectl exec -n creatorvault-prod deployment/creatorvault-frontend -- curl -f http://localhost:3000/api/health
```

### Logs

```bash
# View backend logs
kubectl logs -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend --tail=100 -f

# View frontend logs
kubectl logs -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-frontend --tail=100 -f

# View migration logs
kubectl logs -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend -c migration
```

### Metrics

```bash
# Check HPA status
kubectl get hpa -n creatorvault-prod

# Check resource usage
kubectl top pods -n creatorvault-prod
```

### Prometheus Integration

Enable ServiceMonitor for Prometheus Operator:

```yaml
# backend/values-prod.yaml
serviceMonitor:
  enabled: true
  interval: 30s
  path: /metrics
```

## Scaling

### Manual Scaling

```bash
# Scale backend
kubectl scale deployment creatorvault-backend -n creatorvault-prod --replicas=5

# Scale frontend
kubectl scale deployment creatorvault-frontend -n creatorvault-prod --replicas=5
```

### Autoscaling (HPA)

HPA is enabled by default and scales based on CPU and memory:

```bash
# Check HPA status
kubectl get hpa -n creatorvault-prod

# Describe HPA
kubectl describe hpa creatorvault-backend -n creatorvault-prod
```

## Upgrades and Rollbacks

### Upgrade Application

```bash
# Upgrade backend to new version
helm upgrade creatorvault-backend ./backend \
  --namespace creatorvault-prod \
  --reuse-values \
  --set image.tag=v1.1.0

# Upgrade frontend to new version
helm upgrade creatorvault-frontend ./frontend \
  --namespace creatorvault-prod \
  --reuse-values \
  --set image.tag=v1.1.0
```

### Rollback Deployment

```bash
# Rollback backend
helm rollback creatorvault-backend -n creatorvault-prod

# Rollback frontend
helm rollback creatorvault-frontend -n creatorvault-prod

# Rollback to specific revision
helm rollback creatorvault-backend 3 -n creatorvault-prod
```

### Zero-Downtime Deployments

The charts are configured for zero-downtime deployments:

- Rolling update strategy
- Pod disruption budgets
- Readiness probes
- Pre-stop hooks (if needed)

## Troubleshooting

### Common Issues

#### Pods Not Starting

```bash
# Check pod status
kubectl get pods -n creatorvault-prod

# Describe pod for events
kubectl describe pod <pod-name> -n creatorvault-prod

# Check logs
kubectl logs <pod-name> -n creatorvault-prod
```

#### Migration Failures

```bash
# Check migration logs
kubectl logs <pod-name> -n creatorvault-prod -c migration

# Check database connectivity
kubectl exec -it <pod-name> -n creatorvault-prod -- nc -zv <db-host> 5432
```

#### Ingress Not Working

```bash
# Check ingress status
kubectl get ingress -n creatorvault-prod

# Describe ingress
kubectl describe ingress creatorvault-backend -n creatorvault-prod

# Check ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx
```

#### HPA Not Scaling

```bash
# Check metrics server
kubectl get apiservice v1beta1.metrics.k8s.io -o yaml

# Check HPA status
kubectl describe hpa creatorvault-backend -n creatorvault-prod

# Check pod metrics
kubectl top pods -n creatorvault-prod
```

## Security Best Practices

1. **Use External Secret Management**: Never commit secrets to Git
2. **Enable Network Policies**: Restrict pod-to-pod communication
3. **Use TLS Everywhere**: Enable TLS for ingress and internal communication
4. **Regular Updates**: Keep images and dependencies up to date
5. **Resource Limits**: Always set resource limits to prevent resource exhaustion
6. **RBAC**: Use least-privilege service accounts
7. **Pod Security Standards**: Enable pod security admission
8. **Image Scanning**: Scan images for vulnerabilities before deployment

## Maintenance

### Regular Tasks

```bash
# Update Helm charts
helm repo update

# Check for outdated releases
helm list -n creatorvault-prod

# Clean up old releases
helm history creatorvault-backend -n creatorvault-prod
helm delete --purge <old-release>
```

### Backup and Restore

```bash
# Backup Helm values
helm get values creatorvault-backend -n creatorvault-prod > backend-values-backup.yaml

# Backup database (application-level)
kubectl exec -n creatorvault-prod deployment/creatorvault-backend -- \
  python -m app.scripts.backup_database
```

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Deploy to Production

on:
  push:
    tags:
      - 'v*'

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Configure kubectl
        uses: azure/k8s-set-context@v3
        with:
          kubeconfig: ${{ secrets.KUBE_CONFIG }}

      - name: Deploy Backend
        run: |
          helm upgrade --install creatorvault-backend ./backend \
            --namespace creatorvault-prod \
            --values ./backend/values-prod.yaml \
            --set image.tag=${{ github.ref_name }} \
            --atomic \
            --timeout 10m

      - name: Deploy Frontend
        run: |
          helm upgrade --install creatorvault-frontend ./frontend \
            --namespace creatorvault-prod \
            --values ./frontend/values-prod.yaml \
            --set image.tag=${{ github.ref_name }} \
            --atomic \
            --timeout 10m
```

## Support and Documentation

- **Frontend Chart**: See `frontend/README.md`
- **Backend Chart**: See `backend/README.md`
- **GitHub Issues**: https://github.com/creatorvault/creatorvault/issues
- **Documentation**: https://github.com/creatorvault/creatorvault

## License

Copyright (c) 2024 CreatorVault Team
