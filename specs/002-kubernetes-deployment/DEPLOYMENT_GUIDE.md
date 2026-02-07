# CreatorVault Kubernetes Deployment Guide

**Version**: 1.0.0
**Last Updated**: 2026-02-08
**Target Audience**: DevOps Engineers, Platform Engineers, Developers

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Architecture](#architecture)
4. [Deployment Options](#deployment-options)
5. [Local Deployment (Minikube)](#local-deployment-minikube)
6. [Cloud Deployment](#cloud-deployment)
7. [Configuration](#configuration)
8. [Verification](#verification)
9. [Operations](#operations)
10. [Troubleshooting](#troubleshooting)
11. [References](#references)

## Overview

CreatorVault is a full-stack content idea management application consisting of:
- **Frontend**: Next.js 16 application (port 3000)
- **Backend**: FastAPI application (port 8000)
- **Database**: Neon Serverless PostgreSQL (external)
- **Authentication**: Better Auth with JWT

This guide covers deploying CreatorVault to Kubernetes using Helm charts.

### Deployment Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Kubernetes Cluster                    │
│                                                              │
│  ┌────────────────────────────────────────────────────┐    │
│  │              Namespace: creatorvault                │    │
│  │                                                      │    │
│  │  ┌──────────────────┐      ┌──────────────────┐   │    │
│  │  │    Frontend      │      │     Backend      │   │    │
│  │  │   (Next.js)      │─────▶│    (FastAPI)     │   │    │
│  │  │                  │      │                  │   │    │
│  │  │  Replicas: 1-3   │      │  Replicas: 1-3   │   │    │
│  │  │  Port: 3000      │      │  Port: 8000      │   │    │
│  │  └──────────────────┘      └──────────────────┘   │    │
│  │           │                          │             │    │
│  │           │                          │             │    │
│  │  ┌────────▼────────┐      ┌─────────▼────────┐   │    │
│  │  │  LoadBalancer   │      │   ClusterIP      │   │    │
│  │  │   Service       │      │   Service        │   │    │
│  │  └─────────────────┘      └──────────────────┘   │    │
│  │           │                          │             │    │
│  │  ┌────────▼────────┐      ┌─────────▼────────┐   │    │
│  │  │   ConfigMap     │      │   ConfigMap      │   │    │
│  │  │   + Secret      │      │   + Secret       │   │    │
│  │  └─────────────────┘      └──────────────────┘   │    │
│  └────────────────────────────────────────────────────┘    │
│                                                              │
└──────────────────────────────┬───────────────────────────────┘
                               │
                               ▼
                    ┌──────────────────┐
                    │  Neon PostgreSQL │
                    │   (External)     │
                    └──────────────────┘
```

## Prerequisites

### Required Tools

| Tool | Minimum Version | Purpose |
|------|----------------|---------|
| **kubectl** | 1.28+ | Kubernetes CLI |
| **Helm** | 3.12+ | Package manager |
| **Docker** | 24.0+ | Container runtime |
| **Git** | 2.40+ | Version control |

### Optional Tools

| Tool | Purpose |
|------|---------|
| **Minikube** | Local Kubernetes cluster |
| **kubectl-ai** | AI-powered kubectl assistance |
| **Kagent** | AI-powered cluster management |
| **Docker AI** | Dockerfile optimization |

### System Requirements

**Minimum (Development):**
- CPU: 4 cores
- Memory: 8 GB RAM
- Disk: 20 GB free space

**Recommended (Production):**
- CPU: 8+ cores
- Memory: 16+ GB RAM
- Disk: 100+ GB free space

### Access Requirements

- Kubernetes cluster access (admin for initial setup)
- Container registry access (if using private registry)
- Neon PostgreSQL database (or compatible PostgreSQL)
- Domain name (for production with Ingress)

## Architecture

### Component Overview

#### Frontend (Next.js)

**Purpose**: Web application UI
**Technology**: Next.js 16, React, TypeScript
**Port**: 3000
**Service Type**: LoadBalancer (external access)

**Key Features:**
- Server-side rendering
- Static asset optimization
- API route handlers
- Health check endpoint

**Resource Requirements:**
- Development: 250m CPU, 256Mi memory
- Production: 1000m CPU, 1Gi memory

#### Backend (FastAPI)

**Purpose**: REST API server
**Technology**: Python 3.13+, FastAPI, SQLModel
**Port**: 8000
**Service Type**: ClusterIP (internal only)

**Key Features:**
- RESTful API
- JWT authentication
- Database migrations
- Health check endpoint

**Resource Requirements:**
- Development: 500m CPU, 512Mi memory
- Production: 2000m CPU, 2Gi memory

#### Database (Neon PostgreSQL)

**Purpose**: Data persistence
**Technology**: PostgreSQL 15+ (Neon Serverless)
**Access**: External (via connection string)

**Configuration:**
- Connection pooling via PgBouncer
- SSL/TLS required
- Async driver (psycopg3)

### Networking

**Service Discovery:**
- Frontend → Backend: `http://creatorvault-backend.creatorvault.svc.cluster.local:8000`
- Backend → Database: External connection string

**External Access:**
- Frontend: LoadBalancer IP or Ingress
- Backend: Internal only (accessed via frontend)

**CORS Configuration:**
- Backend allows frontend origin
- Configured via ConfigMap

## Deployment Options

### Option 1: Local Development (Minikube)

**Best for:**
- Local development
- Testing
- Learning Kubernetes

**Pros:**
- Free
- Fast iteration
- Full control

**Cons:**
- Single node
- Limited resources
- Not production-ready

**Guide**: [Minikube Setup](./contracts/MINIKUBE_SETUP.md)

### Option 2: Cloud Managed Kubernetes

**Best for:**
- Production deployments
- Staging environments
- Team collaboration

**Providers:**
- Google Kubernetes Engine (GKE)
- Amazon Elastic Kubernetes Service (EKS)
- Azure Kubernetes Service (AKS)
- DigitalOcean Kubernetes

**Pros:**
- Managed control plane
- Auto-scaling
- High availability
- Production-ready

**Cons:**
- Cost
- Complexity
- Cloud vendor lock-in

## Local Deployment (Minikube)

### Quick Start

```bash
# 1. Start Minikube
minikube start --cpus=6 --memory=12288

# 2. Clone repository
git clone https://github.com/your-org/creatorvault.git
cd creatorvault

# 3. Run deployment script
./scripts/k8s/deploy-minikube.sh dev

# 4. Start tunnel (in separate terminal)
minikube tunnel

# 5. Get frontend URL
kubectl get svc creatorvault-frontend -n creatorvault

# 6. Access application
open http://<EXTERNAL-IP>:3000
```

### Detailed Steps

#### Step 1: Prepare Environment

```bash
# Verify prerequisites
kubectl version --client
helm version
minikube version
docker --version

# Start Minikube with recommended resources
minikube start \
  --cpus=6 \
  --memory=12288 \
  --disk-size=40g \
  --driver=docker

# Enable addons
minikube addons enable metrics-server
minikube addons enable ingress  # Optional
```

#### Step 2: Build Docker Images

**Option A: Build in Minikube (Recommended for local)**

```bash
# Use Minikube's Docker daemon
eval $(minikube docker-env)

# Build images
docker build -t creatorvault-backend:dev ./backend
docker build -t creatorvault-frontend:dev ./frontend

# Verify images
docker images | grep creatorvault
```

**Option B: Build and Push to Registry**

```bash
# Build images
docker build -t registry.example.com/creatorvault-backend:v1.0.0 ./backend
docker build -t registry.example.com/creatorvault-frontend:v1.0.0 ./frontend

# Push to registry
docker push registry.example.com/creatorvault-backend:v1.0.0
docker push registry.example.com/creatorvault-frontend:v1.0.0
```

#### Step 3: Create Namespace

```bash
# Apply namespace configuration
kubectl apply -f k8s/helm/namespace.yaml

# Verify namespace
kubectl get namespace creatorvault
```

#### Step 4: Configure Secrets

```bash
# Run secret setup script
./scripts/k8s/setup-secrets.sh creatorvault

# Or create manually
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault \
  --from-literal=database-url="postgresql+psycopg://user:pass@host.neon.tech:5432/db?sslmode=require" \
  --from-literal=better-auth-secret="$(openssl rand -base64 32)"

# Verify secrets
kubectl get secrets -n creatorvault
```

#### Step 5: Deploy Backend

```bash
# Deploy with Helm
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml \
  --set image.tag=dev \
  --set image.pullPolicy=Never \
  --wait \
  --timeout 5m

# Verify deployment
kubectl get pods -n creatorvault -l app.kubernetes.io/name=creatorvault-backend
```

#### Step 6: Deploy Frontend

```bash
# Deploy with Helm
helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-dev.yaml \
  --set image.tag=dev \
  --set image.pullPolicy=Never \
  --wait \
  --timeout 5m

# Verify deployment
kubectl get pods -n creatorvault -l app.kubernetes.io/name=creatorvault-frontend
```

#### Step 7: Access Application

```bash
# Start tunnel (requires sudo, keep running)
minikube tunnel

# In another terminal, get external IP
export EXTERNAL_IP=$(kubectl get svc creatorvault-frontend -n creatorvault -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Access application
echo "Frontend: http://$EXTERNAL_IP:3000"
open http://$EXTERNAL_IP:3000

# Access backend API docs
kubectl port-forward svc/creatorvault-backend -n creatorvault 8000:8000
open http://localhost:8000/docs
```

## Cloud Deployment

### Google Kubernetes Engine (GKE)

#### Step 1: Create Cluster

```bash
# Set project
gcloud config set project YOUR_PROJECT_ID

# Create cluster
gcloud container clusters create creatorvault-cluster \
  --zone us-central1-a \
  --num-nodes 3 \
  --machine-type n1-standard-2 \
  --enable-autoscaling \
  --min-nodes 3 \
  --max-nodes 10

# Get credentials
gcloud container clusters get-credentials creatorvault-cluster --zone us-central1-a
```

#### Step 2: Build and Push Images

```bash
# Configure Docker for GCR
gcloud auth configure-docker

# Build and tag images
docker build -t gcr.io/YOUR_PROJECT_ID/creatorvault-backend:v1.0.0 ./backend
docker build -t gcr.io/YOUR_PROJECT_ID/creatorvault-frontend:v1.0.0 ./frontend

# Push images
docker push gcr.io/YOUR_PROJECT_ID/creatorvault-backend:v1.0.0
docker push gcr.io/YOUR_PROJECT_ID/creatorvault-frontend:v1.0.0
```

#### Step 3: Deploy Application

```bash
# Create namespace
kubectl apply -f k8s/helm/namespace.yaml

# Create secrets
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault \
  --from-literal=database-url="$DATABASE_URL" \
  --from-literal=better-auth-secret="$BETTER_AUTH_SECRET"

# Deploy backend
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-prod.yaml \
  --set image.repository=gcr.io/YOUR_PROJECT_ID/creatorvault-backend \
  --set image.tag=v1.0.0 \
  --wait

# Deploy frontend
helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-prod.yaml \
  --set image.repository=gcr.io/YOUR_PROJECT_ID/creatorvault-frontend \
  --set image.tag=v1.0.0 \
  --wait
```

### Amazon EKS

```bash
# Create cluster
eksctl create cluster \
  --name creatorvault-cluster \
  --region us-west-2 \
  --nodegroup-name standard-workers \
  --node-type t3.medium \
  --nodes 3 \
  --nodes-min 3 \
  --nodes-max 10 \
  --managed

# Configure kubectl
aws eks update-kubeconfig --name creatorvault-cluster --region us-west-2

# Build and push to ECR
aws ecr get-login-password --region us-west-2 | docker login --username AWS --password-stdin YOUR_ACCOUNT_ID.dkr.ecr.us-west-2.amazonaws.com

docker build -t YOUR_ACCOUNT_ID.dkr.ecr.us-west-2.amazonaws.com/creatorvault-backend:v1.0.0 ./backend
docker push YOUR_ACCOUNT_ID.dkr.ecr.us-west-2.amazonaws.com/creatorvault-backend:v1.0.0

# Deploy (similar to GKE)
```

### Azure AKS

```bash
# Create resource group
az group create --name creatorvault-rg --location eastus

# Create cluster
az aks create \
  --resource-group creatorvault-rg \
  --name creatorvault-cluster \
  --node-count 3 \
  --enable-addons monitoring \
  --generate-ssh-keys

# Get credentials
az aks get-credentials --resource-group creatorvault-rg --name creatorvault-cluster

# Build and push to ACR
az acr login --name yourregistry
docker build -t yourregistry.azurecr.io/creatorvault-backend:v1.0.0 ./backend
docker push yourregistry.azurecr.io/creatorvault-backend:v1.0.0

# Deploy (similar to GKE)
```

## Configuration

### Environment-Specific Values

**Development (values-dev.yaml):**
- Single replica
- Relaxed resource limits
- Debug logging
- No autoscaling

**Production (values-prod.yaml):**
- Multiple replicas (3+)
- Strict resource limits
- Info/Warning logging
- Autoscaling enabled
- PodDisruptionBudget
- Network policies

### Configuration Files

**Backend ConfigMap:**
```yaml
ALLOWED_ORIGINS: "https://app.example.com"
LOG_LEVEL: "INFO"
```

**Frontend ConfigMap:**
```yaml
NEXT_PUBLIC_API_URL: "http://creatorvault-backend:8000"
NODE_ENV: "production"
```

**Secrets (base64 encoded):**
```yaml
database-url: <base64-encoded-connection-string>
better-auth-secret: <base64-encoded-secret>
```

### Customization

**Override values during installation:**
```bash
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-prod.yaml \
  --set replicaCount=5 \
  --set resources.limits.memory=4Gi \
  --set image.tag=v1.0.1
```

## Verification

### Automated Verification

```bash
# Run verification script
./scripts/k8s/verify-deployment.sh creatorvault
```

### Manual Verification

```bash
# Check pods
kubectl get pods -n creatorvault

# Check services
kubectl get svc -n creatorvault

# Check health endpoints
kubectl exec -n creatorvault deployment/creatorvault-backend -- curl -f http://localhost:8000/health
kubectl exec -n creatorvault deployment/creatorvault-frontend -- curl -f http://localhost:3000/api/health

# Check logs
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --tail=50
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-frontend --tail=50
```

**Verification Checklist**: [VERIFICATION_CHECKLIST.md](./contracts/VERIFICATION_CHECKLIST.md)

## Operations

### Updating Deployment

```bash
# Update backend
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-prod.yaml \
  --set image.tag=v1.0.1 \
  --wait

# Monitor rollout
kubectl rollout status deployment/creatorvault-backend -n creatorvault
```

### Scaling

```bash
# Manual scaling
kubectl scale deployment/creatorvault-backend -n creatorvault --replicas=5

# Enable autoscaling
kubectl autoscale deployment/creatorvault-backend -n creatorvault \
  --min=3 --max=10 --cpu-percent=70
```

### Rollback

```bash
# View history
helm history creatorvault-backend -n creatorvault

# Rollback to previous version
helm rollback creatorvault-backend -n creatorvault

# Rollback to specific revision
helm rollback creatorvault-backend 3 -n creatorvault
```

### Monitoring

```bash
# Resource usage
kubectl top pods -n creatorvault
kubectl top nodes

# Events
kubectl get events -n creatorvault --sort-by='.lastTimestamp'

# Logs
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend -f
```

## Troubleshooting

**Common Issues:**
- [Troubleshooting Guide](./TROUBLESHOOTING.md)
- [AI-Assisted Troubleshooting](./contracts/AI_ASSISTED_TROUBLESHOOTING.md)

**Quick Fixes:**

```bash
# Restart deployment
kubectl rollout restart deployment/creatorvault-backend -n creatorvault

# Delete and recreate pod
kubectl delete pod <pod-name> -n creatorvault

# Check pod details
kubectl describe pod <pod-name> -n creatorvault

# Get pod logs
kubectl logs <pod-name> -n creatorvault --previous
```

## References

### Documentation
- [Minikube Setup Guide](./contracts/MINIKUBE_SETUP.md)
- [Environment Configuration](./contracts/ENVIRONMENTS.md)
- [Service Discovery](./contracts/SERVICE_DISCOVERY.md)
- [Health Probes](./contracts/HEALTH_PROBES.md)
- [Secret Management](./contracts/SECRET_MANAGEMENT.md)

### AI Tools
- [Docker AI Usage](./contracts/DOCKER_AI_USAGE.md)
- [kubectl-ai Usage](./contracts/KUBECTL_AI_USAGE.md)
- [Kagent Usage](./contracts/KAGENT_USAGE.md)

### External Resources
- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Helm Documentation](https://helm.sh/docs/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Next.js Deployment](https://nextjs.org/docs/deployment)
