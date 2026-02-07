# Secret Management Best Practices

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Guidelines for secure secret management in Kubernetes

## Overview

Kubernetes Secrets store sensitive information such as passwords, OAuth tokens, SSH keys, and API keys. Proper secret management is critical for application security.

## Core Principles

### 1. Never Commit Secrets to Version Control

**❌ NEVER DO THIS:**
```yaml
# secret.yaml - DO NOT COMMIT
apiVersion: v1
kind: Secret
metadata:
  name: my-secret
stringData:
  password: "my-actual-password-123"  # NEVER commit actual secrets!
```

**✅ DO THIS INSTEAD:**
- Use external secret management tools
- Reference secrets from environment variables
- Use Helm values files that are gitignored
- Document required secrets without including actual values

### 2. Use Appropriate Secret Types

Kubernetes supports different secret types:

| Type | Use Case |
|------|----------|
| `Opaque` | Generic secrets (default) |
| `kubernetes.io/service-account-token` | Service account tokens |
| `kubernetes.io/dockerconfigjson` | Docker registry credentials |
| `kubernetes.io/tls` | TLS certificates |
| `kubernetes.io/basic-auth` | Basic authentication |

**CreatorVault uses `Opaque` type for application secrets.**

### 3. Principle of Least Privilege

- Only grant secret access to pods that need it
- Use RBAC to control who can read/write secrets
- Separate secrets by environment (dev, staging, prod)
- Use different secrets for different services

## Secret Management Strategies

### Development Environment

**For local development (Minikube):**

1. **Manual Secret Creation** (simplest for local dev)
   ```bash
   kubectl create secret generic creatorvault-backend-secret \
     --namespace=creatorvault \
     --from-literal=database-url="postgresql://..." \
     --from-literal=better-auth-secret="dev-secret-123"
   ```

2. **From .env File** (convenient but less secure)
   ```bash
   kubectl create secret generic creatorvault-backend-secret \
     --namespace=creatorvault \
     --from-env-file=.env
   ```

3. **Using Setup Script** (recommended for CreatorVault)
   ```bash
   ./scripts/k8s/setup-secrets.sh creatorvault
   ```

### Production Environment

**For production deployments, use one of these approaches:**

#### Option 1: Sealed Secrets (Recommended for GitOps)

Sealed Secrets encrypt secrets so they can be safely stored in Git.

**Installation:**
```bash
kubectl apply -f https://github.com/bitnami-labs/sealed-secrets/releases/download/v0.24.0/controller.yaml
```

**Usage:**
```bash
# Create regular secret
kubectl create secret generic my-secret \
  --from-literal=password="actual-password" \
  --dry-run=client -o yaml > secret.yaml

# Seal the secret (encrypted)
kubeseal --format=yaml < secret.yaml > sealed-secret.yaml

# Commit sealed-secret.yaml to Git (safe!)
git add sealed-secret.yaml
git commit -m "Add sealed secrets"

# Apply to cluster (controller decrypts automatically)
kubectl apply -f sealed-secret.yaml
```

**Pros:**
- Secrets can be stored in Git safely
- Works well with GitOps workflows
- Automatic decryption in cluster

**Cons:**
- Requires Sealed Secrets controller
- Secrets are cluster-specific

#### Option 2: External Secrets Operator

Integrates with external secret stores (AWS Secrets Manager, HashiCorp Vault, Azure Key Vault, etc.)

**Installation:**
```bash
helm repo add external-secrets https://charts.external-secrets.io
helm install external-secrets external-secrets/external-secrets \
  --namespace external-secrets-system \
  --create-namespace
```

**Usage with AWS Secrets Manager:**
```yaml
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: aws-secrets-manager
  namespace: creatorvault
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-east-1
      auth:
        jwt:
          serviceAccountRef:
            name: external-secrets-sa
---
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: creatorvault-backend-secret
  namespace: creatorvault
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: aws-secrets-manager
    kind: SecretStore
  target:
    name: creatorvault-backend-secret
  data:
  - secretKey: database-url
    remoteRef:
      key: creatorvault/prod/database-url
  - secretKey: better-auth-secret
    remoteRef:
      key: creatorvault/prod/better-auth-secret
```

**Pros:**
- Centralized secret management
- Automatic rotation support
- Audit logging
- Works with existing secret stores

**Cons:**
- Requires external secret store
- More complex setup
- Additional cost for cloud services

#### Option 3: HashiCorp Vault

Enterprise-grade secret management with dynamic secrets, encryption as a service, and detailed audit logs.

**Installation:**
```bash
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault \
  --namespace vault \
  --create-namespace
```

**Usage:**
```bash
# Store secret in Vault
vault kv put secret/creatorvault/database-url value="postgresql://..."

# Use Vault Agent Injector to inject secrets into pods
# (annotation-based approach)
```

**Pros:**
- Dynamic secrets (auto-rotation)
- Encryption as a service
- Detailed audit logs
- Fine-grained access control

**Cons:**
- Complex setup and maintenance
- Requires Vault infrastructure
- Learning curve

## Secret Rotation

### Why Rotate Secrets?

- Limit exposure window if secrets are compromised
- Comply with security policies
- Reduce risk from insider threats

### Rotation Strategy

1. **Manual Rotation** (for development)
   ```bash
   # Update secret
   kubectl create secret generic creatorvault-backend-secret \
     --namespace=creatorvault \
     --from-literal=database-url="new-value" \
     --dry-run=client -o yaml | kubectl apply -f -

   # Restart pods to pick up new secret
   kubectl rollout restart deployment/creatorvault-backend -n creatorvault
   ```

2. **Automated Rotation** (for production)
   - Use External Secrets Operator with automatic refresh
   - Use Vault dynamic secrets
   - Implement application-level secret refresh

### Rotation Checklist

- [ ] Generate new secret value
- [ ] Update secret in Kubernetes
- [ ] Restart affected pods
- [ ] Verify application functionality
- [ ] Revoke old secret value
- [ ] Document rotation in audit log

## Security Best Practices

### 1. Encryption at Rest

Enable encryption at rest for Kubernetes secrets:

```yaml
# /etc/kubernetes/encryption-config.yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources:
      - secrets
    providers:
      - aescbc:
          keys:
            - name: key1
              secret: <base64-encoded-32-byte-key>
      - identity: {}
```

### 2. RBAC for Secret Access

Limit who can read secrets:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: secret-reader
  namespace: creatorvault
rules:
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["creatorvault-backend-secret"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: read-secrets
  namespace: creatorvault
subjects:
- kind: ServiceAccount
  name: creatorvault-backend
  namespace: creatorvault
roleRef:
  kind: Role
  name: secret-reader
  apiGroup: rbac.authorization.k8s.io
```

### 3. Audit Logging

Enable audit logging for secret access:

```yaml
# audit-policy.yaml
apiVersion: audit.k8s.io/v1
kind: Policy
rules:
- level: RequestResponse
  resources:
  - group: ""
    resources: ["secrets"]
```

### 4. Secret Scanning

Use tools to prevent secret leaks:

- **git-secrets**: Prevents committing secrets to Git
- **truffleHog**: Scans Git history for secrets
- **detect-secrets**: Pre-commit hook for secret detection

```bash
# Install git-secrets
brew install git-secrets  # macOS
apt-get install git-secrets  # Linux

# Setup for repository
git secrets --install
git secrets --register-aws
```

### 5. Environment Variable Injection

Inject secrets as environment variables (not files when possible):

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: backend
spec:
  containers:
  - name: backend
    image: creatorvault-backend:latest
    env:
    - name: DATABASE_URL
      valueFrom:
        secretKeyRef:
          name: creatorvault-backend-secret
          key: database-url
    - name: BETTER_AUTH_SECRET
      valueFrom:
        secretKeyRef:
          name: creatorvault-backend-secret
          key: better-auth-secret
```

## CreatorVault Secret Structure

### Backend Secrets

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: creatorvault-backend-secret
  namespace: creatorvault
type: Opaque
stringData:
  database-url: "postgresql+psycopg://user:pass@host:5432/db"
  better-auth-secret: "random-secret-key-here"
  openai-api-key: "sk-..."
  openrouter-api-key: "sk-..."
  qwen-refresh-token: "refresh-token-here"
```

### Frontend Secrets

Frontend typically shares `BETTER_AUTH_SECRET` with backend and may need `DATABASE_URL` for Better Auth session storage.

## Troubleshooting

### Secret Not Found

```bash
# List secrets in namespace
kubectl get secrets -n creatorvault

# Describe secret (shows keys but not values)
kubectl describe secret creatorvault-backend-secret -n creatorvault

# View secret values (base64 encoded)
kubectl get secret creatorvault-backend-secret -n creatorvault -o yaml
```

### Pod Cannot Access Secret

1. Check RBAC permissions
2. Verify secret exists in same namespace as pod
3. Check secret key names match environment variable references
4. Verify ServiceAccount has access

### Secret Update Not Reflected

Pods don't automatically reload secrets. Options:

1. **Restart pods manually:**
   ```bash
   kubectl rollout restart deployment/creatorvault-backend -n creatorvault
   ```

2. **Use Reloader** (automatic pod restart on secret change):
   ```bash
   helm repo add stakater https://stakater.github.io/stakater-charts
   helm install reloader stakater/reloader --namespace kube-system
   ```

## References

- [Kubernetes Secrets Documentation](https://kubernetes.io/docs/concepts/configuration/secret/)
- [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets)
- [External Secrets Operator](https://external-secrets.io/)
- [HashiCorp Vault](https://www.vaultproject.io/)
- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
