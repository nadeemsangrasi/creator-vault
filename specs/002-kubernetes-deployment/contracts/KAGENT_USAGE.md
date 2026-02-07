# Kagent Usage Guide

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Leverage Kagent for AI-powered Kubernetes cluster management and operations

## Overview

Kagent is an AI-powered Kubernetes agent that provides intelligent cluster management, automated troubleshooting, and operational assistance. Unlike kubectl-ai which focuses on command generation, Kagent acts as an autonomous agent that can analyze, diagnose, and even remediate issues.

## What is Kagent?

Kagent is an AI agent that:
- Monitors cluster health continuously
- Automatically diagnoses issues
- Suggests and applies remediation actions
- Provides intelligent insights about cluster state
- Learns from cluster patterns and behaviors
- Assists with capacity planning and optimization
- Generates operational reports

## Installation

### Prerequisites

- Kubernetes cluster (1.28+)
- kubectl configured
- Helm 3.12+
- Cluster admin access (for installation)

### Install via Helm

```bash
# Add Kagent Helm repository
helm repo add kagent https://kagent.io/charts
helm repo update

# Create namespace
kubectl create namespace kagent-system

# Install Kagent
helm install kagent kagent/kagent \
  --namespace kagent-system \
  --set apiKey="your-openai-api-key" \
  --set cluster.name="creatorvault-cluster"
```

### Configuration

```bash
# Create configuration file
cat > kagent-config.yaml <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: kagent-config
  namespace: kagent-system
data:
  config.yaml: |
    cluster:
      name: creatorvault-cluster
      environment: development

    ai:
      provider: openai
      model: gpt-4
      temperature: 0.2

    monitoring:
      enabled: true
      interval: 30s
      namespaces:
        - creatorvault
        - default

    automation:
      enabled: true
      autoRemediate: false  # Require approval for actions
      maxActions: 5

    notifications:
      slack:
        enabled: false
        webhook: ""
      email:
        enabled: false
EOF

kubectl apply -f kagent-config.yaml
```

## Basic Usage

### Access Kagent CLI

```bash
# Install Kagent CLI
curl -fsSL https://kagent.io/install.sh | bash

# Verify installation
kagent version

# Connect to cluster
kagent connect --cluster creatorvault-cluster
```

### Interactive Mode

```bash
# Start interactive session
kagent chat

# Example conversation:
You: "What's the health status of my cluster?"
Kagent: "Analyzing cluster health...
✅ Control plane: Healthy
✅ Nodes: 3/3 ready
⚠️  Pods: 2 pods in CrashLoopBackOff
✅ Services: All services have endpoints
⚠️  Resources: Node 'worker-1' at 85% memory usage

Would you like me to investigate the crashing pods?"

You: "Yes, investigate the crashing pods"
Kagent: "Analyzing pods in CrashLoopBackOff...
[Detailed analysis follows]"
```

## Common Use Cases for CreatorVault

### 1. Cluster Health Monitoring

**Continuous Health Checks:**
```bash
# Enable continuous monitoring
kagent monitor start --namespace creatorvault

# View health dashboard
kagent dashboard

# Get health summary
kagent health summary
```

**Example Output:**
```
Cluster Health Summary - creatorvault namespace
================================================

Overall Status: ⚠️  Warning

Components:
✅ Deployments: 2/2 available
✅ Services: 2/2 with endpoints
⚠️  Pods: 1 pod restarting frequently
✅ ConfigMaps: All present
✅ Secrets: All present

Issues Detected:
1. Pod 'creatorvault-backend-7d8f9c-xyz' has 5 restarts in last hour
   Cause: OOMKilled
   Recommendation: Increase memory limit from 512Mi to 1Gi

2. Node 'worker-1' memory usage at 85%
   Recommendation: Consider scaling cluster or optimizing workloads

Would you like me to apply recommended fixes? (yes/no)
```

### 2. Automated Troubleshooting

**Diagnose Issues:**
```bash
# Diagnose specific pod
kagent diagnose pod creatorvault-backend-7d8f9c-xyz

# Diagnose deployment
kagent diagnose deployment creatorvault-backend

# Diagnose entire namespace
kagent diagnose namespace creatorvault
```

**Example Diagnosis:**
```
Diagnosing: creatorvault-backend-7d8f9c-xyz
===========================================

Status: CrashLoopBackOff
Restarts: 5 in last hour

Root Cause Analysis:
1. Container exits with code 137 (OOMKilled)
2. Memory usage pattern shows steady increase
3. No memory limit set in deployment

Evidence:
- Last 3 restarts all due to OOM
- Memory usage reaches 512Mi before crash
- Application logs show no errors before termination

Recommended Actions:
1. Immediate: Increase memory limit to 1Gi
   Command: kubectl set resources deployment creatorvault-backend --limits=memory=1Gi

2. Short-term: Investigate memory leak
   - Enable memory profiling
   - Review database connection pooling
   - Check for unclosed resources

3. Long-term: Implement memory monitoring
   - Set up alerts for memory usage > 80%
   - Add memory metrics to dashboard

Apply immediate fix? (yes/no)
```

### 3. Intelligent Recommendations

**Get Optimization Suggestions:**
```bash
# Analyze deployment for improvements
kagent analyze deployment creatorvault-backend

# Get cost optimization suggestions
kagent optimize costs --namespace creatorvault

# Get security recommendations
kagent security scan --namespace creatorvault
```

**Example Recommendations:**
```
Optimization Recommendations - creatorvault-backend
===================================================

Performance:
1. ⚡ Add resource requests for better scheduling
   Current: No requests set
   Recommended: cpu=200m, memory=256Mi
   Impact: Better pod placement, reduced scheduling time

2. ⚡ Enable horizontal pod autoscaling
   Current: Fixed 1 replica
   Recommended: HPA with 1-5 replicas, target CPU 70%
   Impact: Better handling of traffic spikes

Security:
1. 🔒 Run as non-root user
   Current: Running as root (UID 0)
   Recommended: Add securityContext with runAsNonRoot: true
   Impact: Reduced attack surface

2. 🔒 Add network policies
   Current: No network policies
   Recommended: Restrict ingress to frontend only
   Impact: Better network isolation

Reliability:
1. 💪 Add PodDisruptionBudget
   Current: No PDB configured
   Recommended: minAvailable: 1
   Impact: Prevent complete service disruption during updates

Apply all recommendations? (yes/no/selective)
```

### 4. Capacity Planning

**Analyze Resource Usage:**
```bash
# Get capacity report
kagent capacity report --namespace creatorvault

# Predict future resource needs
kagent capacity predict --days 30

# Get scaling recommendations
kagent capacity recommend
```

**Example Report:**
```
Capacity Report - creatorvault namespace
=========================================

Current Usage:
- CPU: 1.2 cores / 4 cores allocated (30%)
- Memory: 3.5 GB / 8 GB allocated (44%)
- Storage: 15 GB / 50 GB allocated (30%)

Trends (Last 7 days):
- CPU: +5% increase
- Memory: +12% increase
- Storage: +2% increase

Predictions (Next 30 days):
- CPU: Will reach 45% utilization
- Memory: Will reach 68% utilization
- Storage: Will reach 36% utilization

Recommendations:
✅ Current capacity sufficient for next 30 days
⚠️  Consider adding memory if growth continues
💡 Optimize backend memory usage to reduce growth rate

Suggested Actions:
1. Monitor memory usage weekly
2. Investigate memory growth in backend
3. Plan for additional node if memory trend continues
```

### 5. Automated Remediation

**Configure Auto-Remediation:**
```bash
# Enable auto-remediation for specific issues
kagent remediate config --auto-restart-crashloop=true
kagent remediate config --auto-scale-on-high-cpu=true
kagent remediate config --auto-cleanup-failed-pods=true

# View remediation history
kagent remediate history

# Rollback remediation
kagent remediate rollback <action-id>
```

**Example Auto-Remediation:**
```
Auto-Remediation Event
======================

Timestamp: 2026-02-08 14:30:00 UTC
Issue Detected: Pod creatorvault-backend-xyz in CrashLoopBackOff
Root Cause: OOMKilled (exit code 137)

Actions Taken:
1. ✅ Increased memory limit: 512Mi → 1Gi
   Command: kubectl set resources deployment creatorvault-backend --limits=memory=1Gi
   Result: Success

2. ✅ Restarted deployment
   Command: kubectl rollout restart deployment/creatorvault-backend
   Result: Success

3. ✅ Verified pod stability
   Result: Pod running for 5 minutes without restart

Outcome: ✅ Issue resolved
Confidence: 95%

Monitoring: Continuing to monitor for 1 hour
Notification: Sent to #ops-alerts Slack channel
```

### 6. Deployment Assistance

**Guided Deployment:**
```bash
# Start deployment wizard
kagent deploy guide

# Example interaction:
Kagent: "I'll help you deploy CreatorVault. What would you like to deploy?"
You: "Backend and frontend services"

Kagent: "I see you have Helm charts. Let me analyze them...
✅ Charts are valid
⚠️  Missing: Database secret
⚠️  Missing: Auth secret

Would you like me to help create the secrets?"
You: "Yes"

Kagent: "I'll create the secrets securely. Please provide:
1. Database URL (will be encrypted)
2. Auth secret (will be generated if not provided)

[Interactive secret creation follows]

Secrets created. Ready to deploy. Proceed? (yes/no)"
You: "Yes"

Kagent: "Deploying...
✅ Backend deployed successfully
✅ Frontend deployed successfully
✅ All pods are running
✅ Services have endpoints
✅ Health checks passing

Deployment complete! 🎉

Access your application:
Frontend: http://<external-ip>:3000
Backend API: http://<cluster-ip>:8000

Would you like me to run verification tests?"
```

### 7. Incident Response

**Handle Incidents:**
```bash
# Report incident
kagent incident report "Frontend is down"

# Get incident analysis
kagent incident analyze <incident-id>

# Get remediation steps
kagent incident remediate <incident-id>
```

**Example Incident Response:**
```
Incident Analysis - Frontend Down
==================================

Incident ID: INC-2026-02-08-001
Severity: High
Status: Investigating

Timeline:
14:25:00 - User reports frontend inaccessible
14:25:30 - Kagent detects LoadBalancer service has no endpoints
14:26:00 - Root cause identified: All frontend pods in ImagePullBackOff

Root Cause:
Image 'creatorvault-frontend:latest' not found in registry
Recent change: Deployment updated 5 minutes ago

Impact:
- Frontend completely unavailable
- Backend still operational
- No data loss

Remediation Steps:
1. Immediate: Rollback to previous version
   Command: kubectl rollout undo deployment/creatorvault-frontend
   ETA: 30 seconds

2. Verify: Check pods are running
   Command: kubectl get pods -l app=creatorvault-frontend
   ETA: 1 minute

3. Root cause fix: Push correct image to registry
   Action: Build and push image with correct tag

Execute immediate remediation? (yes/no)
```

## Advanced Features

### 1. Pattern Learning

**Kagent learns from your cluster:**
```bash
# View learned patterns
kagent patterns list

# Example patterns:
- "Backend typically restarts once per day at 3 AM (scheduled job)"
- "Frontend CPU spikes every Monday 9 AM (weekly traffic pattern)"
- "Database connections increase gradually, then drop sharply (batch job pattern)"
```

### 2. Predictive Alerts

**Get alerts before issues occur:**
```bash
# Configure predictive alerts
kagent alerts config --predictive=true

# Example alert:
"⚠️  Prediction: Backend pod likely to OOM in next 2 hours
Based on: Memory usage increasing 50MB/hour, current: 850MB, limit: 1GB
Recommendation: Increase memory limit or investigate memory leak
Confidence: 85%"
```

### 3. Runbook Automation

**Create and execute runbooks:**
```bash
# Create runbook
kagent runbook create deployment-recovery

# Example runbook:
"""
name: deployment-recovery
description: Recover failed deployment
steps:
  1. Check pod status
  2. Review recent changes
  3. Check logs for errors
  4. Rollback if necessary
  5. Verify recovery
"""

# Execute runbook
kagent runbook execute deployment-recovery --deployment=creatorvault-backend
```

### 4. Multi-Cluster Management

**Manage multiple clusters:**
```bash
# Add clusters
kagent cluster add production --kubeconfig=prod-config
kagent cluster add staging --kubeconfig=staging-config

# Compare clusters
kagent cluster compare production staging

# Sync configurations
kagent cluster sync production staging --dry-run
```

## Integration with CreatorVault Workflow

### Development Workflow

```bash
# Morning health check
kagent health summary

# Deploy changes
kagent deploy guide

# Monitor deployment
kagent monitor deployment creatorvault-backend --duration=5m

# Verify
kagent verify deployment creatorvault-backend
```

### Operations Workflow

```bash
# Daily operations
kagent health summary --daily-report

# Respond to alerts
kagent incident analyze <incident-id>
kagent incident remediate <incident-id>

# Weekly review
kagent capacity report --weekly
kagent security scan --weekly
```

### Troubleshooting Workflow

```bash
# Issue reported
kagent diagnose namespace creatorvault

# Get recommendations
kagent analyze deployment <deployment-name>

# Apply fixes
kagent remediate apply <recommendation-id>

# Verify
kagent verify namespace creatorvault
```

## Best Practices

### 1. Start with Monitoring Only

```bash
# Enable monitoring, disable auto-remediation initially
kagent config set automation.autoRemediate false
kagent config set monitoring.enabled true
```

### 2. Review Recommendations Before Applying

```bash
# Always review before applying
kagent analyze deployment creatorvault-backend --dry-run
# Review output
kagent analyze deployment creatorvault-backend --apply
```

### 3. Use Approval Workflows

```yaml
# Configure approval requirements
automation:
  requireApproval: true
  approvers:
    - ops-team
    - platform-team
```

### 4. Monitor Kagent Actions

```bash
# Review what Kagent has done
kagent audit log --last 24h

# Review specific action
kagent audit show <action-id>
```

## Security Considerations

1. **RBAC Configuration:**
   ```yaml
   # Limit Kagent permissions
   apiVersion: rbac.authorization.k8s.io/v1
   kind: Role
   metadata:
     name: kagent-role
   rules:
   - apiGroups: [""]
     resources: ["pods", "services"]
     verbs: ["get", "list", "watch"]
   - apiGroups: ["apps"]
     resources: ["deployments"]
     verbs: ["get", "list", "watch", "patch"]
   ```

2. **Audit Logging:**
   ```bash
   # Enable comprehensive audit logging
   kagent config set audit.enabled true
   kagent config set audit.level detailed
   ```

3. **API Key Protection:**
   ```bash
   # Use Kubernetes secrets for API keys
   kubectl create secret generic kagent-api-key \
     --from-literal=openai-key="your-key" \
     -n kagent-system
   ```

## Limitations

**Kagent cannot:**
- Make decisions that require business context
- Access resources outside configured namespaces
- Perform actions without proper RBAC permissions
- Guarantee 100% accurate predictions

**Kagent can:**
- Monitor and analyze cluster state
- Provide intelligent recommendations
- Automate routine operations
- Learn from cluster patterns
- Assist with troubleshooting

## Comparison: Kagent vs kubectl-ai

| Feature | Kagent | kubectl-ai |
|---------|--------|------------|
| **Command Generation** | ✅ Yes | ✅ Yes |
| **Continuous Monitoring** | ✅ Yes | ❌ No |
| **Auto-Remediation** | ✅ Yes | ❌ No |
| **Pattern Learning** | ✅ Yes | ❌ No |
| **Predictive Alerts** | ✅ Yes | ❌ No |
| **Incident Management** | ✅ Yes | ❌ No |
| **Capacity Planning** | ✅ Yes | ❌ No |
| **Installation** | Cluster-wide | CLI tool |
| **Use Case** | Operations & SRE | Development & Ad-hoc |

**When to use Kagent:**
- Production cluster management
- Automated operations
- Incident response
- Capacity planning
- Continuous monitoring

**When to use kubectl-ai:**
- Quick command generation
- Learning Kubernetes
- Ad-hoc queries
- Development tasks

## References

- [Kagent Documentation](https://kagent.io/docs)
- [Kagent GitHub](https://github.com/kagent-ai/kagent)
- [Kubernetes Operators](https://kubernetes.io/docs/concepts/extend-kubernetes/operator/)
- [SRE Best Practices](https://sre.google/books/)
