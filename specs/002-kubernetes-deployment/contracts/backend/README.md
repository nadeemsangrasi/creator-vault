# CreatorVault Backend Helm Chart

This Helm chart deploys the CreatorVault Backend (FastAPI) application to Kubernetes with automatic database migrations.

## Prerequisites

- Kubernetes 1.27+
- Helm 3.0+
- PostgreSQL database (Neon Serverless or self-hosted)
- Ingress controller (nginx recommended)
- cert-manager (for TLS certificates)

## Installation

### Development Environment

```bash
# Create namespace
kubectl apply -f ../namespace.yaml

# Create secrets (replace with actual values)
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault-dev \
  --from-literal=database-password='your-db-password' \
  --from-literal=jwt-secret-key='your-jwt-secret' \
  --from-literal=jwt-algorithm='HS256' \
  --from-literal=access-token-expire-minutes='30' \
  --from-literal=refresh-token-expire-days='7' \
  --from-literal=better-auth-secret='your-auth-secret' \
  --from-literal=encryption-key='your-encryption-key'

# Install with development values
helm install creatorvault-backend . \
  --namespace creatorvault-dev \
  --values values-dev.yaml \
  --set image.tag=dev-latest
```

### Production Environment

```bash
# Create namespace
kubectl apply -f ../namespace.yaml

# For production, use external secret management (Sealed Secrets, External Secrets Operator, or Vault)
# Example with Sealed Secrets:
# kubeseal --format=yaml < secret.yaml > sealed-secret.yaml
# kubectl apply -f sealed-secret.yaml

# Install with production values
helm install creatorvault-backend . \
  --namespace creatorvault-prod \
  --values values-prod.yaml \
  --set image.tag=v1.0.0
```

## Configuration

### Key Configuration Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `replicaCount` | Number of replicas | `2` |
| `image.repository` | Image repository | `creatorvault/backend` |
| `image.tag` | Image tag | `""` (uses appVersion) |
| `image.pullPolicy` | Image pull policy | `IfNotPresent` |
| `service.type` | Service type | `ClusterIP` |
| `service.port` | Service port | `8000` |
| `ingress.enabled` | Enable ingress | `false` |
| `resources.limits.cpu` | CPU limit | `1000m` |
| `resources.limits.memory` | Memory limit | `1Gi` |
| `autoscaling.enabled` | Enable HPA | `true` |
| `migration.enabled` | Enable init container for migrations | `true` |

### Database Configuration

Configure database connection in `values.yaml`:

```yaml
database:
  host: "postgres.creatorvault.svc.cluster.local"
  port: "5432"
  name: "creatorvault"
  user: "creatorvault"
  sslMode: "require"
  poolSize: "20"
  maxOverflow: "10"
```

### Environment Variables

```yaml
env:
  ENVIRONMENT: production
  API_V1_PREFIX: "/api/v1"
  PROJECT_NAME: "CreatorVault API"
  BACKEND_CORS_ORIGINS: '["https://creatorvault.io"]'
  LOG_LEVEL: "info"
  WORKERS_COUNT: "4"
```

### Secrets Management

**IMPORTANT**: Never commit secrets to version control!

For production, use one of these approaches:

#### 1. Sealed Secrets (Recommended)

```bash
# Install sealed-secrets controller
kubectl apply -f https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.24.0/controller.yaml

# Create and seal secret
kubectl create secret generic creatorvault-backend-secret \
  --dry-run=client -o yaml \
  --from-literal=database-password='your-password' \
  | kubeseal -o yaml > sealed-secret.yaml

kubectl apply -f sealed-secret.yaml
```

#### 2. External Secrets Operator

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: creatorvault-backend-secret
spec:
  secretStoreRef:
    name: vault-backend
    kind: SecretStore
  target:
    name: creatorvault-backend-secret
  data:
  - secretKey: database-password
    remoteRef:
      key: creatorvault/database
      property: password
```

#### 3. HashiCorp Vault

Use Vault Agent Injector to inject secrets at runtime.

## Database Migrations

The chart includes an init container that automatically runs Alembic migrations before starting the application:

```yaml
migration:
  enabled: true
  command:
    - "alembic"
    - "upgrade"
    - "head"
```

### Manual Migration

To run migrations manually:

```bash
# Get pod name
POD=$(kubectl get pod -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend -o jsonpath='{.items[0].metadata.name}')

# Run migration
kubectl exec -it -n creatorvault-prod $POD -- alembic upgrade head

# Check migration status
kubectl exec -it -n creatorvault-prod $POD -- alembic current

# View migration history
kubectl exec -it -n creatorvault-prod $POD -- alembic history
```

## Upgrading

```bash
# Upgrade with new values
helm upgrade creatorvault-backend . \
  --namespace creatorvault-prod \
  --values values-prod.yaml \
  --set image.tag=v1.1.0

# Upgrade with migration disabled (if needed)
helm upgrade creatorvault-backend . \
  --namespace creatorvault-prod \
  --values values-prod.yaml \
  --set migration.enabled=false
```

## Uninstalling

```bash
helm uninstall creatorvault-backend --namespace creatorvault-prod
```

## Health Checks

The chart configures three types of probes:

- **Liveness Probe**: Checks if the container is alive (`/health`)
- **Readiness Probe**: Checks if the container is ready to serve traffic (`/health/ready`)
- **Startup Probe**: Checks if the application has started (`/health`)

## API Documentation

Once deployed, access the API documentation:

- **Swagger UI**: `http://<service-url>/docs`
- **ReDoc**: `http://<service-url>/redoc`
- **OpenAPI JSON**: `http://<service-url>/openapi.json`

## Autoscaling

Horizontal Pod Autoscaler (HPA) is enabled by default and scales based on:
- CPU utilization (70% target)
- Memory utilization (80% target)

## Security

### Container Security

- Runs as non-root user (UID 1000)
- Read-only root filesystem (configurable)
- Drops all capabilities
- Security context with seccomp profile

### Network Security

Enable network policies for production:

```yaml
networkPolicy:
  enabled: true
```

This restricts:
- Ingress: Only from frontend pods and ingress controller
- Egress: Only to database, DNS, and HTTPS endpoints

### Secret Rotation

Regularly rotate secrets:

```bash
# Update secret
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault-prod \
  --from-literal=database-password='new-password' \
  --dry-run=client -o yaml | kubectl apply -f -

# Restart deployment to pick up new secrets
kubectl rollout restart deployment/creatorvault-backend -n creatorvault-prod
```

## Monitoring

### Prometheus Integration

Enable ServiceMonitor for Prometheus Operator:

```yaml
serviceMonitor:
  enabled: true
  interval: 30s
  path: /metrics
```

### Logging

View application logs:

```bash
# All pods
kubectl logs -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend --tail=100 -f

# Specific pod
kubectl logs -n creatorvault-prod <pod-name> --tail=100 -f

# Migration logs (init container)
kubectl logs -n creatorvault-prod <pod-name> -c migration
```

## Troubleshooting

### Check Deployment Status

```bash
kubectl get deployment creatorvault-backend -n creatorvault-prod
kubectl describe deployment creatorvault-backend -n creatorvault-prod
```

### Check Pod Status

```bash
kubectl get pods -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend
kubectl describe pod -n creatorvault-prod <pod-name>
```

### Database Connection Issues

```bash
# Test database connectivity
kubectl exec -it -n creatorvault-prod <pod-name> -- python -c "
from sqlalchemy import create_engine
import os
engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    print('Database connection successful!')
"
```

### Migration Failures

```bash
# Check migration logs
kubectl logs -n creatorvault-prod <pod-name> -c migration

# Check current migration version
kubectl exec -it -n creatorvault-prod <pod-name> -- alembic current

# Rollback migration (if needed)
kubectl exec -it -n creatorvault-prod <pod-name> -- alembic downgrade -1
```

### Performance Issues

```bash
# Check HPA status
kubectl get hpa -n creatorvault-prod

# Check resource usage
kubectl top pods -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-backend

# Check database connection pool
kubectl exec -it -n creatorvault-prod <pod-name> -- python -c "
from app.core.database import engine
print(f'Pool size: {engine.pool.size()}')
print(f'Checked out: {engine.pool.checkedout()}')
"
```

## Best Practices

1. **Always use external secret management in production**
2. **Enable network policies for security**
3. **Configure resource limits appropriately**
4. **Monitor database connection pool metrics**
5. **Set up alerts for failed migrations**
6. **Use pod disruption budgets for high availability**
7. **Regularly update dependencies and base images**
8. **Test migrations in staging before production**

## Support

For issues and questions:
- GitHub Issues: https://github.com/creatorvault/creatorvault/issues
- Documentation: https://github.com/creatorvault/creatorvault
- API Documentation: http://<service-url>/docs
