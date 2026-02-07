# Minikube Setup and Deployment Guide

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Deploy CreatorVault to local Minikube cluster for development and testing

## Overview

Minikube is a local Kubernetes cluster that runs on your machine, perfect for development, testing, and learning Kubernetes. This guide walks through setting up Minikube and deploying CreatorVault.

## Prerequisites

### Required Tools

| Tool | Minimum Version | Purpose |
|------|----------------|---------|
| **kubectl** | 1.28+ | Kubernetes command-line tool |
| **Helm** | 3.12+ | Kubernetes package manager |
| **Minikube** | 1.32+ | Local Kubernetes cluster |
| **Docker** | 24.0+ | Container runtime (or alternative) |

### System Requirements

**Minimum:**
- CPU: 4 cores
- Memory: 8 GB RAM
- Disk: 20 GB free space

**Recommended:**
- CPU: 6+ cores
- Memory: 12+ GB RAM
- Disk: 40+ GB free space

## Installation

### 1. Install kubectl

**macOS (Homebrew):**
```bash
brew install kubectl
```

**Linux:**
```bash
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
```

**Windows (Chocolatey):**
```powershell
choco install kubernetes-cli
```

**Verify:**
```bash
kubectl version --client
```

### 2. Install Helm

**macOS (Homebrew):**
```bash
brew install helm
```

**Linux:**
```bash
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

**Windows (Chocolatey):**
```powershell
choco install kubernetes-helm
```

**Verify:**
```bash
helm version
```

### 3. Install Minikube

**macOS (Homebrew):**
```bash
brew install minikube
```

**Linux:**
```bash
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube
```

**Windows (Chocolatey):**
```powershell
choco install minikube
```

**Verify:**
```bash
minikube version
```

### 4. Install Docker (or alternative runtime)

**macOS:**
```bash
brew install --cask docker
```

**Linux:**
```bash
# Install Docker Engine
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

**Windows:**
- Download Docker Desktop from https://www.docker.com/products/docker-desktop

**Alternative Runtimes:**
- **Podman**: `brew install podman` (macOS) or `sudo apt install podman` (Linux)
- **containerd**: Built into Minikube
- **CRI-O**: Built into Minikube

## Minikube Cluster Setup

### Start Minikube Cluster

**Basic Start (4 CPUs, 8GB RAM):**
```bash
minikube start --cpus=4 --memory=8192
```

**Recommended Start (6 CPUs, 12GB RAM):**
```bash
minikube start --cpus=6 --memory=12288 --disk-size=40g
```

**With Specific Driver:**
```bash
# Docker driver (default)
minikube start --driver=docker --cpus=6 --memory=12288

# Podman driver
minikube start --driver=podman --cpus=6 --memory=12288

# VirtualBox driver
minikube start --driver=virtualbox --cpus=6 --memory=12288
```

**With Kubernetes Version:**
```bash
minikube start --kubernetes-version=v1.28.0 --cpus=6 --memory=12288
```

### Verify Cluster

```bash
# Check cluster status
minikube status

# Check nodes
kubectl get nodes

# Check system pods
kubectl get pods -n kube-system
```

**Expected Output:**
```
minikube
type: Control Plane
host: Running
kubelet: Running
apiserver: Running
kubeconfig: Configured
```

### Enable Addons

**Metrics Server (for resource monitoring):**
```bash
minikube addons enable metrics-server
```

**Ingress (optional, for advanced routing):**
```bash
minikube addons enable ingress
```

**Dashboard (optional, for GUI):**
```bash
minikube addons enable dashboard
minikube dashboard
```

## Deploy CreatorVault

### Option 1: Automated Deployment (Recommended)

Use the provided deployment script:

```bash
# From project root
./scripts/k8s/deploy-minikube.sh dev
```

**What it does:**
1. Checks prerequisites (kubectl, helm, minikube)
2. Starts Minikube if not running
3. Creates `creatorvault` namespace
4. Sets up secrets (prompts for values)
5. Deploys backend with Helm
6. Deploys frontend with Helm
7. Waits for pods to be ready
8. Displays access information

### Option 2: Manual Deployment

**Step 1: Create Namespace**
```bash
kubectl apply -f k8s/helm/namespace.yaml
```

**Step 2: Create Secrets**
```bash
# Run secret setup script
./scripts/k8s/setup-secrets.sh creatorvault

# Or create manually
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault \
  --from-literal=database-url="postgresql+psycopg://user:pass@host:5432/db" \
  --from-literal=better-auth-secret="your-secret-key-here"
```

**Step 3: Deploy Backend**
```bash
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml \
  --wait \
  --timeout 5m
```

**Step 4: Deploy Frontend**
```bash
helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-dev.yaml \
  --wait \
  --timeout 5m
```

**Step 5: Wait for Pods**
```bash
kubectl wait --for=condition=ready pod \
  -l app.kubernetes.io/name=creatorvault-backend \
  -n creatorvault \
  --timeout=300s

kubectl wait --for=condition=ready pod \
  -l app.kubernetes.io/name=creatorvault-frontend \
  -n creatorvault \
  --timeout=300s
```

## Access the Application

### Frontend Access

**Start Minikube Tunnel (Required for LoadBalancer):**
```bash
# In a separate terminal (requires sudo)
minikube tunnel
```

**Get External IP:**
```bash
kubectl get svc creatorvault-frontend -n creatorvault
```

**Access Application:**
```bash
# Get the EXTERNAL-IP from above command
export EXTERNAL_IP=$(kubectl get svc creatorvault-frontend -n creatorvault -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Open in browser
open http://$EXTERNAL_IP:3000
# Or on Linux
xdg-open http://$EXTERNAL_IP:3000
```

### Backend API Access

**Option 1: Port Forward**
```bash
kubectl port-forward svc/creatorvault-backend -n creatorvault 8000:8000
```

Then access at: http://localhost:8000

**Option 2: Internal DNS (from frontend pods)**
```
http://creatorvault-backend.creatorvault.svc.cluster.local:8000
```

### Health Checks

**Backend Health:**
```bash
kubectl exec -n creatorvault deployment/creatorvault-backend -- \
  curl -f http://localhost:8000/health
```

**Frontend Health:**
```bash
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -f http://localhost:3000/api/health
```

## Verification

### Run Verification Script

```bash
./scripts/k8s/verify-deployment.sh creatorvault
```

**What it checks:**
- ✅ Namespace exists
- ✅ Pods are running
- ✅ Services are accessible
- ✅ ConfigMaps exist
- ✅ Secrets exist
- ✅ Health endpoints respond
- ✅ No errors in logs
- ✅ Resource usage

### Manual Verification

**Check Pods:**
```bash
kubectl get pods -n creatorvault
```

**Check Services:**
```bash
kubectl get svc -n creatorvault
```

**Check Logs:**
```bash
# Backend logs
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --tail=50

# Frontend logs
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-frontend --tail=50
```

**Check Events:**
```bash
kubectl get events -n creatorvault --sort-by='.lastTimestamp'
```

## Common Operations

### Update Deployment

**Update Backend:**
```bash
helm upgrade creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml \
  --wait
```

**Update Frontend:**
```bash
helm upgrade creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-dev.yaml \
  --wait
```

### Restart Pods

**Restart Backend:**
```bash
kubectl rollout restart deployment/creatorvault-backend -n creatorvault
```

**Restart Frontend:**
```bash
kubectl rollout restart deployment/creatorvault-frontend -n creatorvault
```

### Scale Replicas

**Scale Backend:**
```bash
kubectl scale deployment/creatorvault-backend -n creatorvault --replicas=2
```

**Scale Frontend:**
```bash
kubectl scale deployment/creatorvault-frontend -n creatorvault --replicas=3
```

### View Resource Usage

```bash
# Enable metrics-server if not already enabled
minikube addons enable metrics-server

# Wait a minute for metrics to be collected
sleep 60

# View pod resource usage
kubectl top pods -n creatorvault

# View node resource usage
kubectl top nodes
```

### Delete Deployment

**Delete Everything:**
```bash
# Delete Helm releases
helm uninstall creatorvault-backend -n creatorvault
helm uninstall creatorvault-frontend -n creatorvault

# Delete namespace (removes all resources)
kubectl delete namespace creatorvault
```

**Keep Namespace, Delete Releases:**
```bash
helm uninstall creatorvault-backend -n creatorvault
helm uninstall creatorvault-frontend -n creatorvault
```

## Troubleshooting

### Minikube Won't Start

**Issue**: `minikube start` fails

**Solutions:**
```bash
# Delete and recreate cluster
minikube delete
minikube start --cpus=6 --memory=12288

# Try different driver
minikube start --driver=docker --cpus=6 --memory=12288

# Check system resources
docker system df
docker system prune -a
```

### Pods Stuck in Pending

**Issue**: Pods show `Pending` status

**Debug:**
```bash
kubectl describe pod <pod-name> -n creatorvault
```

**Common Causes:**
- Insufficient resources: Increase Minikube memory/CPU
- Image pull errors: Check image name and registry
- PVC not bound: Check PersistentVolumeClaim status

**Solutions:**
```bash
# Increase resources
minikube delete
minikube start --cpus=6 --memory=12288

# Check events
kubectl get events -n creatorvault --sort-by='.lastTimestamp'
```

### Pods Stuck in CrashLoopBackOff

**Issue**: Pods keep restarting

**Debug:**
```bash
# Check logs
kubectl logs -n creatorvault <pod-name> --previous

# Describe pod
kubectl describe pod <pod-name> -n creatorvault
```

**Common Causes:**
- Missing secrets: Verify secrets exist
- Database connection failed: Check DATABASE_URL
- Health check failing: Check probe configuration

### LoadBalancer IP Pending

**Issue**: `kubectl get svc` shows `<pending>` for EXTERNAL-IP

**Solution:**
```bash
# Start minikube tunnel in separate terminal
minikube tunnel
```

**Note**: Requires sudo password and must stay running

### Cannot Access Application

**Issue**: Browser cannot reach application

**Debug:**
```bash
# Check service
kubectl get svc creatorvault-frontend -n creatorvault

# Check if tunnel is running
ps aux | grep "minikube tunnel"

# Test from within cluster
kubectl exec -n creatorvault deployment/creatorvault-frontend -- \
  curl -f http://localhost:3000/api/health
```

**Solutions:**
1. Ensure `minikube tunnel` is running
2. Check firewall settings
3. Try port-forward instead: `kubectl port-forward svc/creatorvault-frontend -n creatorvault 3000:3000`

### Database Connection Errors

**Issue**: Backend cannot connect to database

**Debug:**
```bash
# Check secret exists
kubectl get secret creatorvault-backend-secret -n creatorvault

# Check secret value (base64 encoded)
kubectl get secret creatorvault-backend-secret -n creatorvault -o yaml

# Check backend logs
kubectl logs -n creatorvault -l app.kubernetes.io/name=creatorvault-backend --tail=100
```

**Solutions:**
1. Verify DATABASE_URL format: `postgresql+psycopg://user:pass@host:5432/db`
2. Ensure database is accessible from Minikube
3. Check network connectivity: `kubectl exec -n creatorvault deployment/creatorvault-backend -- ping <db-host>`

## Performance Optimization

### Increase Resources

```bash
# Stop Minikube
minikube stop

# Delete and recreate with more resources
minikube delete
minikube start --cpus=8 --memory=16384 --disk-size=50g
```

### Enable Caching

```bash
# Use Minikube's Docker daemon for faster builds
eval $(minikube docker-env)

# Build images directly in Minikube
docker build -t creatorvault-backend:dev ./backend
docker build -t creatorvault-frontend:dev ./frontend
```

### Optimize Image Pulls

```bash
# Use local images (skip pull)
# In values.yaml, set:
# image:
#   pullPolicy: Never
```

## Advanced Configuration

### Use Custom Domain

**Add to /etc/hosts:**
```bash
# Get Minikube IP
minikube ip

# Add to /etc/hosts
echo "$(minikube ip) creatorvault.local" | sudo tee -a /etc/hosts
```

**Access at**: http://creatorvault.local:3000

### Enable Ingress

```bash
# Enable ingress addon
minikube addons enable ingress

# Create Ingress resource
kubectl apply -f k8s/ingress.yaml

# Access via hostname
curl http://creatorvault.local
```

### Persistent Storage

```bash
# Minikube provides default StorageClass
kubectl get storageclass

# PVCs will automatically provision PVs
kubectl get pvc -n creatorvault
kubectl get pv
```

## Cleanup

### Stop Minikube (Keep Cluster)

```bash
minikube stop
```

### Delete Minikube Cluster

```bash
minikube delete
```

### Remove All Minikube Data

```bash
minikube delete --all --purge
```

## Next Steps

After successful deployment:

1. **Test Application**: Verify all features work correctly
2. **Monitor Resources**: Use `kubectl top` to check usage
3. **Review Logs**: Check for errors or warnings
4. **Experiment**: Try scaling, updating, rolling back
5. **Production Planning**: Consider cloud deployment (GKE, EKS, AKS)

## References

- [Minikube Documentation](https://minikube.sigs.k8s.io/docs/)
- [kubectl Cheat Sheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/)
- [Helm Documentation](https://helm.sh/docs/)
- [Kubernetes Tutorials](https://kubernetes.io/docs/tutorials/)
