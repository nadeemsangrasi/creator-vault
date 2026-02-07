# kubectl-ai Usage Guide

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Leverage kubectl-ai for AI-powered Kubernetes operations and troubleshooting

## Overview

kubectl-ai is an AI-powered kubectl plugin that helps with Kubernetes operations by translating natural language commands into kubectl commands, explaining Kubernetes concepts, and assisting with troubleshooting.

## What is kubectl-ai?

kubectl-ai is a kubectl plugin that:
- Converts natural language to kubectl commands
- Explains Kubernetes resources and concepts
- Helps troubleshoot cluster issues
- Generates YAML manifests from descriptions
- Provides best practice recommendations
- Assists with debugging pods and deployments

## Installation

### Prerequisites

- kubectl 1.28+
- OpenAI API key (or compatible LLM API)
- Go 1.21+ (for building from source)

### Install via Krew

```bash
# Install Krew (kubectl plugin manager)
(
  set -x; cd "$(mktemp -d)" &&
  OS="$(uname | tr '[:upper:]' '[:lower:]')" &&
  ARCH="$(uname -m | sed -e 's/x86_64/amd64/' -e 's/\(arm\)\(64\)\?.*/\1\2/' -e 's/aarch64$/arm64/')" &&
  KREW="krew-${OS}_${ARCH}" &&
  curl -fsSLO "https://github.com/kubernetes-sigs/krew/releases/latest/download/${KREW}.tar.gz" &&
  tar zxvf "${KREW}.tar.gz" &&
  ./"${KREW}" install krew
)

# Add to PATH
export PATH="${KREW_ROOT:-$HOME/.krew}/bin:$PATH"

# Install kubectl-ai
kubectl krew install ai
```

### Install from Source

```bash
# Clone repository
git clone https://github.com/sozercan/kubectl-ai.git
cd kubectl-ai

# Build and install
go build -o kubectl-ai cmd/kubectl-ai/main.go
sudo mv kubectl-ai /usr/local/bin/

# Verify installation
kubectl ai version
```

### Configuration

```bash
# Set OpenAI API key
export OPENAI_API_KEY="your-api-key-here"

# Or use config file
mkdir -p ~/.kubectl-ai
cat > ~/.kubectl-ai/config.yaml <<EOF
apiKey: your-api-key-here
model: gpt-4
temperature: 0.0
EOF
```

## Basic Usage

### Natural Language to kubectl Commands

**Convert natural language to kubectl commands:**

```bash
# Get pods
kubectl ai "show me all pods in the creatorvault namespace"
# Generates: kubectl get pods -n creatorvault

# Describe deployment
kubectl ai "describe the backend deployment"
# Generates: kubectl describe deployment creatorvault-backend

# Scale deployment
kubectl ai "scale the frontend to 3 replicas"
# Generates: kubectl scale deployment creatorvault-frontend --replicas=3
```

### Execute Commands Directly

```bash
# Add --execute flag to run the command
kubectl ai "get all pods" --execute

# Or use shorthand
kubectl ai "get all pods" -e
```

## Common Use Cases for CreatorVault

### 1. Deployment Operations

**Deploy Application:**
```bash
kubectl ai "deploy the creatorvault backend with 2 replicas"
# Generates deployment command or YAML

kubectl ai "create a service for the backend on port 8000"
# Generates service YAML
```

**Scale Application:**
```bash
kubectl ai "scale backend to 3 replicas" -e
# Executes: kubectl scale deployment creatorvault-backend --replicas=3

kubectl ai "how many replicas does the frontend have?"
# Generates: kubectl get deployment creatorvault-frontend -o jsonpath='{.spec.replicas}'
```

**Update Deployment:**
```bash
kubectl ai "update backend image to version 1.2.0"
# Generates: kubectl set image deployment/creatorvault-backend backend=creatorvault-backend:1.2.0

kubectl ai "restart the frontend deployment" -e
# Executes: kubectl rollout restart deployment/creatorvault-frontend
```

### 2. Troubleshooting

**Check Pod Status:**
```bash
kubectl ai "why is my backend pod not running?"
# Analyzes pod status and provides diagnosis

kubectl ai "show me pods that are not ready"
# Generates: kubectl get pods --field-selector=status.phase!=Running

kubectl ai "what's wrong with the backend pod?"
# Generates commands to check logs, events, and describe pod
```

**View Logs:**
```bash
kubectl ai "show me the last 50 lines of backend logs"
# Generates: kubectl logs -l app.kubernetes.io/name=creatorvault-backend --tail=50

kubectl ai "show me error logs from the frontend"
# Generates: kubectl logs -l app.kubernetes.io/name=creatorvault-frontend | grep -i error

kubectl ai "follow logs from all backend pods"
# Generates: kubectl logs -l app.kubernetes.io/name=creatorvault-backend -f
```

**Check Events:**
```bash
kubectl ai "show me recent events in creatorvault namespace"
# Generates: kubectl get events -n creatorvault --sort-by='.lastTimestamp'

kubectl ai "show me warning events"
# Generates: kubectl get events --field-selector type=Warning
```

### 3. Resource Management

**Check Resource Usage:**
```bash
kubectl ai "how much CPU is the backend using?"
# Generates: kubectl top pod -l app.kubernetes.io/name=creatorvault-backend

kubectl ai "show me pods using more than 80% memory"
# Generates command to check resource usage with filtering

kubectl ai "what are the resource limits for backend?"
# Generates: kubectl get deployment creatorvault-backend -o jsonpath='{.spec.template.spec.containers[0].resources}'
```

**Manage Resources:**
```bash
kubectl ai "set backend memory limit to 2Gi"
# Generates: kubectl set resources deployment creatorvault-backend --limits=memory=2Gi

kubectl ai "increase frontend CPU request to 200m"
# Generates: kubectl set resources deployment creatorvault-frontend --requests=cpu=200m
```

### 4. Configuration Management

**ConfigMaps and Secrets:**
```bash
kubectl ai "show me the backend configmap"
# Generates: kubectl get configmap creatorvault-backend-config -o yaml

kubectl ai "update the API URL in frontend config"
# Provides steps to update ConfigMap

kubectl ai "create a secret for database credentials"
# Generates: kubectl create secret generic db-secret --from-literal=...
```

**Environment Variables:**
```bash
kubectl ai "what environment variables does the backend use?"
# Generates: kubectl get deployment creatorvault-backend -o jsonpath='{.spec.template.spec.containers[0].env}'

kubectl ai "add LOG_LEVEL=DEBUG to backend"
# Generates command to update deployment with new env var
```

### 5. Networking

**Services and Endpoints:**
```bash
kubectl ai "show me all services in creatorvault namespace"
# Generates: kubectl get svc -n creatorvault

kubectl ai "what's the external IP of the frontend service?"
# Generates: kubectl get svc creatorvault-frontend -o jsonpath='{.status.loadBalancer.ingress[0].ip}'

kubectl ai "check if backend service has endpoints"
# Generates: kubectl get endpoints creatorvault-backend
```

**Network Troubleshooting:**
```bash
kubectl ai "test connectivity from frontend to backend"
# Generates: kubectl exec deployment/creatorvault-frontend -- curl http://creatorvault-backend:8000/health

kubectl ai "why can't frontend reach backend?"
# Provides diagnostic steps for network issues
```

### 6. Health Checks

**Probe Status:**
```bash
kubectl ai "show me health check status for backend"
# Generates: kubectl describe pod -l app.kubernetes.io/name=creatorvault-backend | grep -A 5 "Liveness\|Readiness"

kubectl ai "why is the backend pod failing health checks?"
# Analyzes probe configuration and provides diagnosis

kubectl ai "show me pods with failing readiness probes"
# Generates command to filter pods by readiness status
```

### 7. Rollouts and Updates

**Deployment History:**
```bash
kubectl ai "show me backend deployment history"
# Generates: kubectl rollout history deployment/creatorvault-backend

kubectl ai "what changed in the last deployment?"
# Generates: kubectl rollout history deployment/creatorvault-backend --revision=2
```

**Rollback:**
```bash
kubectl ai "rollback backend to previous version"
# Generates: kubectl rollout undo deployment/creatorvault-backend

kubectl ai "rollback to revision 3"
# Generates: kubectl rollout undo deployment/creatorvault-backend --to-revision=3
```

**Monitor Rollout:**
```bash
kubectl ai "watch the frontend rollout status"
# Generates: kubectl rollout status deployment/creatorvault-frontend -w

kubectl ai "pause the backend rollout"
# Generates: kubectl rollout pause deployment/creatorvault-backend
```

## Advanced Usage

### Generate YAML Manifests

```bash
kubectl ai "create a deployment YAML for a Python FastAPI app"
# Generates complete deployment YAML with best practices

kubectl ai "create a service YAML for internal communication on port 8000"
# Generates ClusterIP service YAML

kubectl ai "create a configmap YAML with database settings"
# Generates ConfigMap YAML template
```

### Explain Kubernetes Concepts

```bash
kubectl ai "explain what a StatefulSet is"
# Provides detailed explanation

kubectl ai "what's the difference between ClusterIP and LoadBalancer?"
# Compares service types

kubectl ai "how do health probes work?"
# Explains liveness, readiness, and startup probes
```

### Best Practice Recommendations

```bash
kubectl ai "review my deployment for best practices" --file deployment.yaml
# Analyzes YAML and suggests improvements

kubectl ai "what security settings should I add to my pod?"
# Recommends security context, RBAC, network policies

kubectl ai "how should I configure resource limits?"
# Provides guidance based on workload type
```

## Troubleshooting Workflows

### Workflow 1: Pod CrashLoopBackOff

```bash
# Step 1: Identify the issue
kubectl ai "why is my backend pod in CrashLoopBackOff?"

# Step 2: Check logs
kubectl ai "show me logs from the crashed backend pod" -e

# Step 3: Describe pod
kubectl ai "describe the backend pod and show events" -e

# Step 4: Check configuration
kubectl ai "show me the backend deployment configuration"

# Step 5: Get recommendations
kubectl ai "how do I fix CrashLoopBackOff for a FastAPI app?"
```

### Workflow 2: Service Not Accessible

```bash
# Step 1: Check service
kubectl ai "show me the frontend service details" -e

# Step 2: Check endpoints
kubectl ai "does the frontend service have endpoints?" -e

# Step 3: Test connectivity
kubectl ai "test if I can reach the frontend service from another pod"

# Step 4: Check network policies
kubectl ai "show me network policies affecting the frontend"

# Step 5: Diagnose
kubectl ai "why can't I access my LoadBalancer service?"
```

### Workflow 3: High Resource Usage

```bash
# Step 1: Check current usage
kubectl ai "show me resource usage for all pods" -e

# Step 2: Identify high consumers
kubectl ai "which pods are using the most memory?"

# Step 3: Check limits
kubectl ai "what are the resource limits for high-usage pods?"

# Step 4: Analyze trends
kubectl ai "how do I monitor resource usage over time?"

# Step 5: Optimize
kubectl ai "how should I adjust resource limits for a FastAPI app?"
```

## Integration with CreatorVault Workflow

### During Development

```bash
# Quick checks
kubectl ai "are all my pods running?" -e
kubectl ai "show me any errors in logs" -e

# Configuration updates
kubectl ai "update backend environment variable"
kubectl ai "restart pods to pick up new config" -e
```

### During Deployment

```bash
# Pre-deployment checks
kubectl ai "verify namespace exists" -e
kubectl ai "check if secrets are configured" -e

# Deploy
kubectl ai "deploy using helm chart"
kubectl ai "watch deployment progress" -e

# Post-deployment validation
kubectl ai "verify all pods are healthy" -e
kubectl ai "test service connectivity" -e
```

### During Operations

```bash
# Monitoring
kubectl ai "show me pod status summary"
kubectl ai "check for any warning events"

# Scaling
kubectl ai "scale based on current load"

# Troubleshooting
kubectl ai "diagnose why pod is not ready"
kubectl ai "show me recent errors"
```

## Best Practices

### 1. Review Before Executing

```bash
# Review command first
kubectl ai "delete all pods"
# Review the generated command

# Then execute if safe
kubectl ai "delete all pods" -e
```

### 2. Use Specific Namespaces

```bash
# Specify namespace
kubectl ai "show pods in creatorvault namespace"

# Or set default namespace
kubectl config set-context --current --namespace=creatorvault
kubectl ai "show all pods"
```

### 3. Combine with Traditional kubectl

```bash
# Use kubectl-ai for complex queries
kubectl ai "show pods with high restart count"

# Use regular kubectl for simple operations
kubectl get pods
```

### 4. Learn from Generated Commands

```bash
# See what command is generated
kubectl ai "show me pods sorted by age"
# Learn: kubectl get pods --sort-by=.metadata.creationTimestamp

# Use that knowledge directly next time
kubectl get pods --sort-by=.metadata.creationTimestamp
```

## Limitations

**kubectl-ai cannot:**
- Execute destructive operations without confirmation
- Access cluster without proper kubectl configuration
- Modify resources without appropriate RBAC permissions
- Guarantee 100% accurate command generation

**kubectl-ai can:**
- Generate kubectl commands from natural language
- Explain Kubernetes concepts
- Provide troubleshooting guidance
- Suggest best practices
- Analyze YAML manifests

## Configuration Options

### Model Selection

```yaml
# ~/.kubectl-ai/config.yaml
model: gpt-4  # or gpt-3.5-turbo, claude-3, etc.
temperature: 0.0  # Lower = more deterministic
maxTokens: 2000
```

### Custom Prompts

```yaml
# Add custom context
systemPrompt: |
  You are helping with a FastAPI application deployed on Kubernetes.
  The application uses PostgreSQL database and Better Auth for authentication.
  Namespace: creatorvault
  Backend: creatorvault-backend
  Frontend: creatorvault-frontend
```

## Security Considerations

1. **API Key Protection:**
   ```bash
   # Don't commit API keys
   echo "OPENAI_API_KEY=..." >> ~/.bashrc
   # Or use secret management
   ```

2. **Review Commands:**
   - Always review generated commands before executing
   - Be cautious with delete operations
   - Verify namespace and resource names

3. **RBAC:**
   - kubectl-ai respects your kubectl RBAC permissions
   - Cannot perform operations you don't have access to

## References

- [kubectl-ai GitHub](https://github.com/sozercan/kubectl-ai)
- [kubectl Plugin Guide](https://kubernetes.io/docs/tasks/extend-kubectl/kubectl-plugins/)
- [Krew Plugin Manager](https://krew.sigs.k8s.io/)
