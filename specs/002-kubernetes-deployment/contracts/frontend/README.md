# CreatorVault Frontend Helm Chart

This Helm chart deploys the CreatorVault Frontend (Next.js 16) application to Kubernetes.

## Prerequisites

- Kubernetes 1.27+
- Helm 3.0+
- Ingress controller (nginx recommended)
- cert-manager (for TLS certificates)

## Installation

### Development Environment

```bash
# Create namespace
kubectl apply -f ../namespace.yaml

# Install with development values
helm install creatorvault-frontend . \
  --namespace creatorvault-dev \
  --values values-dev.yaml \
  --set image.tag=dev-latest
```

### Production Environment

```bash
# Create namespace
kubectl apply -f ../namespace.yaml

# Install with production values
helm install creatorvault-frontend . \
  --namespace creatorvault-prod \
  --values values-prod.yaml \
  --set image.tag=v1.0.0
```

## Configuration

### Key Configuration Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `replicaCount` | Number of replicas | `2` |
| `image.repository` | Image repository | `creatorvault/frontend` |
| `image.tag` | Image tag | `""` (uses appVersion) |
| `image.pullPolicy` | Image pull policy | `IfNotPresent` |
| `service.type` | Service type | `ClusterIP` |
| `service.port` | Service port | `80` |
| `ingress.enabled` | Enable ingress | `false` |
| `ingress.className` | Ingress class | `nginx` |
| `resources.limits.cpu` | CPU limit | `500m` |
| `resources.limits.memory` | Memory limit | `512Mi` |
| `autoscaling.enabled` | Enable HPA | `true` |
| `autoscaling.minReplicas` | Minimum replicas | `2` |
| `autoscaling.maxReplicas` | Maximum replicas | `10` |

### Environment Variables

Configure environment variables in `values.yaml`:

```yaml
env:
  NODE_ENV: production
  NEXT_PUBLIC_API_URL: "http://creatorvault-backend:8000"
  BETTER_AUTH_URL: "http://creatorvault-backend:8000/api/auth"
  NEXT_PUBLIC_ENABLE_ANALYTICS: "false"
```

## Upgrading

```bash
# Upgrade with new values
helm upgrade creatorvault-frontend . \
  --namespace creatorvault-prod \
  --values values-prod.yaml \
  --set image.tag=v1.1.0
```

## Uninstalling

```bash
helm uninstall creatorvault-frontend --namespace creatorvault-prod
```

## Health Checks

The chart configures three types of probes:

- **Liveness Probe**: Checks if the container is alive (`/api/health`)
- **Readiness Probe**: Checks if the container is ready to serve traffic (`/api/health`)
- **Startup Probe**: Checks if the application has started (`/api/health`)

## Autoscaling

Horizontal Pod Autoscaler (HPA) is enabled by default and scales based on:
- CPU utilization (70% target)
- Memory utilization (80% target)

## Security

- Runs as non-root user (UID 1000)
- Read-only root filesystem (configurable)
- Drops all capabilities
- Security context with seccomp profile

## Network Policies

Network policies can be enabled to restrict traffic:

```yaml
networkPolicy:
  enabled: true
```

## Monitoring

The chart supports Prometheus monitoring through pod annotations:

```yaml
podAnnotations:
  prometheus.io/scrape: "true"
  prometheus.io/port: "3000"
  prometheus.io/path: "/api/metrics"
```

## Troubleshooting

### Check pod status
```bash
kubectl get pods -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-frontend
```

### View logs
```bash
kubectl logs -n creatorvault-prod -l app.kubernetes.io/name=creatorvault-frontend --tail=100 -f
```

### Describe pod
```bash
kubectl describe pod -n creatorvault-prod <pod-name>
```

### Check HPA status
```bash
kubectl get hpa -n creatorvault-prod
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/creatorvault/creatorvault/issues
- Documentation: https://github.com/creatorvault/creatorvault
