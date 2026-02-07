# Implementation Plan: Phase 4: Local Kubernetes Deployment

**Branch**: `002-kubernetes-deployment` | **Date**: 2026-02-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-kubernetes-deployment/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Deploy CreatorVault full-stack application (Next.js frontend + FastAPI backend) to local Minikube cluster using Helm charts. This includes creating production-ready Docker images, Kubernetes manifests with proper configuration management, health probes, init containers for database migrations, and service networking. The deployment will use a dedicated "creatorvault" namespace with ConfigMaps for non-sensitive configuration and Secrets for credentials. Frontend will be exposed via LoadBalancer service while backend remains internal via ClusterIP.

## Technical Context

**Language/Version**:
- Frontend: Node.js 20+ with Next.js 16.1.1, TypeScript 5+
- Backend: Python 3.13+ (managed by `uv`)

**Primary Dependencies**:
- Docker Desktop 4.53+ with Docker AI Agent (Gordon)
- Kubernetes CLI (kubectl)
- Helm 4
- Minikube (local Kubernetes cluster)
- kubectl-ai and Kagent (AI-powered Kubernetes tools)

**Storage**:
- External Neon Serverless PostgreSQL (no in-cluster database)
- Optional PersistentVolumes for log storage (P3 priority)

**Testing**:
- `helm lint` for chart validation
- `helm template` for manifest preview
- `kubectl describe` for deployment verification
- End-to-end testing of deployed application

**Target Platform**:
- Minikube (local Kubernetes cluster)
- Linux/macOS/Windows with Docker Desktop

**Project Type**: Web application (frontend + backend microservices)

**Performance Goals**:
- Docker build time: <5 minutes for both images
- Pod startup time: <2 minutes to Running state
- Frontend image size: <300MB
- Backend image size: <800MB (revised from spec's 500MB)
- API response time: <200ms p95 (maintained from Phase 2)

**Constraints**:
- Must work on local Minikube (no cloud dependencies)
- Backend port must be configurable (currently hardcoded to 7860 for HF Spaces)
- Frontend needs health endpoint (currently missing)
- Database migrations must run before backend starts
- All secrets must be externalized (no hardcoded credentials)
- LoadBalancer service requires `minikube tunnel` running

**Scale/Scope**:
- 2 services (frontend, backend)
- 2 Helm charts (can be combined into umbrella chart)
- 15 user scenarios with acceptance criteria
- 82 functional requirements
- 10 edge cases
- Target: Single developer local deployment

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### ✅ Spec-Driven Development (Principle I)
- Comprehensive spec.md with 15 user scenarios and 82 functional requirements
- Plan.md being created before implementation
- Tasks.md will be generated after plan approval

### ✅ Privacy-First Creator Ecosystem (Principle II)
- All secrets managed via Kubernetes Secrets
- Database credentials never hardcoded
- JWT secrets externalized
- Better Auth integration maintained

### ✅ AI-Assisted, Human-Centric (Principle III)
- Docker AI (Gordon) for Dockerfile optimization
- kubectl-ai and Kagent for Kubernetes operations
- Context7 MCP for documentation lookup
- Human approval required for all manifests

### ✅ Smallest Viable Diff & Clean Code (Principle IV)
- Reusing existing backend Dockerfile (optimization only)
- Creating minimal frontend Dockerfile
- Helm charts follow standard structure
- No premature abstractions

### ✅ Phase-Based Evolution (Principle V)
- Phase 1 (Console App): ✅ COMPLETED
- Phase 2 (Full-Stack Web): ✅ COMPLETED
- Phase 3 (AI Chatbot): ✅ COMPLETED
- Phase 4 (Local Kubernetes): 🔄 IN PROGRESS ⬅ CURRENT PHASE
- Phase 5 (Cloud Deployment): 📋 PLANNED

### ✅ Observability & Debuggability (Principle VI)
- Health check endpoints for both services
- Structured logging maintained from Phase 2
- Kubernetes events and logs accessible via kubectl
- Liveness and readiness probes configured

### ⚠️ Phase 3 Quality Gates (Principle VII)
- Phase 3 is complete, moving to Phase 4
- All Phase 3 deliverables validated
- AI chatbot functionality working end-to-end

### 🔍 Phase 4 Readiness Check
**Prerequisites for Phase 4:**
- ✅ Working Next.js frontend (Phase 2)
- ✅ Working FastAPI backend (Phase 2)
- ✅ AI chatbot integration (Phase 3)
- ✅ Backend Dockerfile exists (needs optimization)
- ❌ Frontend Dockerfile missing (BLOCKER)
- ❌ Frontend health endpoint missing (BLOCKER)
- ⚠️ Backend port hardcoded to 7860 (needs fix)
- ⚠️ Environment variable documentation incomplete

**Gate Status**: ⚠️ CONDITIONAL PASS - Can proceed with Phase 0 research to resolve blockers

## Project Structure

### Documentation (this feature)

```text
specs/002-kubernetes-deployment/
├── spec.md              # Feature specification (COMPLETED)
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (Kubernetes resources model)
├── quickstart.md        # Phase 1 output (deployment guide)
├── contracts/           # Phase 1 output (Kubernetes manifests)
│   ├── frontend/        # Frontend Helm chart structure
│   ├── backend/         # Backend Helm chart structure
│   └── umbrella/        # Optional umbrella chart
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
# Web application structure (frontend + backend)
backend/
├── src/                 # FastAPI application code (existing)
├── Dockerfile           # Multi-stage production Dockerfile (EXISTS - needs optimization)
├── docker-compose.yml   # Local development orchestration (EXISTS)
├── pyproject.toml       # Python dependencies (uv)
├── requirements.txt     # Frozen dependencies
└── .dockerignore        # Docker build exclusions (NEEDS CREATION)

frontend/
├── src/                 # Next.js application code (existing)
├── app/                 # Next.js App Router pages (existing)
├── components/          # React components (existing)
├── public/              # Static assets (existing)
├── Dockerfile           # Multi-stage production Dockerfile (NEEDS CREATION)
├── next.config.ts       # Next.js configuration (EXISTS - needs standalone output)
├── package.json         # Node.js dependencies (existing)
└── .dockerignore        # Docker build exclusions (NEEDS CREATION)

# Kubernetes deployment artifacts (NEW)
k8s/
├── helm/
│   ├── creatorvault-frontend/
│   │   ├── Chart.yaml
│   │   ├── values.yaml
│   │   ├── values-dev.yaml
│   │   ├── values-prod.yaml
│   │   └── templates/
│   │       ├── deployment.yaml
│   │       ├── service.yaml
│   │       ├── configmap.yaml
│   │       ├── secret.yaml
│   │       ├── hpa.yaml
│   │       └── _helpers.tpl
│   ├── creatorvault-backend/
│   │   ├── Chart.yaml
│   │   ├── values.yaml
│   │   ├── values-dev.yaml
│   │   ├── values-prod.yaml
│   │   └── templates/
│   │       ├── deployment.yaml
│   │       ├── service.yaml
│   │       ├── configmap.yaml
│   │       ├── secret.yaml
│   │       ├── hpa.yaml
│   │       └── _helpers.tpl
│   └── creatorvault/       # Optional umbrella chart
│       ├── Chart.yaml
│       ├── values.yaml
│       └── charts/
│           ├── frontend/   # Dependency on frontend chart
│           └── backend/    # Dependency on backend chart
├── namespace.yaml          # Namespace definition
└── README.md               # Deployment instructions

# Scripts and automation (NEW)
scripts/
├── docker/
│   ├── build-frontend.sh   # Frontend Docker build script
│   ├── build-backend.sh    # Backend Docker build script
│   └── push-images.sh      # Image registry push script
└── k8s/
    ├── deploy-minikube.sh  # One-command Minikube deployment
    ├── setup-secrets.sh    # Secret creation from .env
    └── verify-deployment.sh # Health check verification
```

**Structure Decision**: Web application structure with separate frontend and backend services. Kubernetes manifests organized under `k8s/helm/` following Helm best practices. Each service gets its own Helm chart for independent versioning and deployment. Optional umbrella chart for coordinated deployments. Scripts directory for automation and developer experience.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| N/A | No constitution violations | All requirements align with constitution principles |

## Phase 0: Research & Unknowns

### Research Tasks

1. **Frontend Dockerfile Best Practices**
   - Research: Next.js 16 standalone output mode for Docker
   - Research: Multi-stage build patterns for Node.js applications
   - Research: Alpine vs Debian base images for Next.js
   - Skill: `/docker-containerization`, `/nextjs16`
   - MCP: Context7 lookup for "Next.js Docker production deployment"

2. **Backend Port Configuration Strategy**
   - Research: Environment variable injection in Docker CMD
   - Research: Kubernetes port configuration via ConfigMap
   - Current issue: Port 7860 hardcoded for Hugging Face Spaces
   - Target: Configurable port (default 8000 for Kubernetes)
   - Skill: `/docker-containerization`, `/scaffolding-fastapi`

3. **Frontend Health Endpoint Implementation**
   - Research: Next.js API routes for health checks
   - Research: Kubernetes liveness vs readiness probe patterns
   - Current state: Backend has `/health`, frontend missing
   - Target: `/api/health` endpoint in Next.js
   - Skill: `/nextjs16`, `/kubernetes`

4. **Database Migration Init Container Pattern**
   - Research: Alembic migrations in Kubernetes init containers
   - Research: Database connection retry logic
   - Research: Migration failure handling and rollback
   - Skill: `/kubernetes`, `/database-schema-sqlmodel`
   - MCP: Context7 lookup for "Kubernetes init containers database migrations"

5. **Kubernetes Resource Requests and Limits**
   - Research: Best practices for resource allocation
   - Current spec: Limits only (no requests) - ANTI-PATTERN
   - Target: Both requests and limits for proper scheduling
   - Recommended values:
     - Frontend: requests(cpu: 100m, memory: 128Mi), limits(cpu: 500m, memory: 512Mi)
     - Backend: requests(cpu: 200m, memory: 256Mi), limits(cpu: 1000m, memory: 1Gi)
   - Skill: `/kubernetes`, `/helm`

6. **Environment Variable Management**
   - Research: ConfigMap vs Secret decision criteria
   - Research: Better Auth secret sharing between frontend/backend
   - Document all required environment variables:
     - Backend: DATABASE_URL, BETTER_AUTH_SECRET, OPENAI_API_KEY, QWEN_CLIENT_ID, QWEN_REFRESH_TOKEN, ALLOWED_ORIGINS
     - Frontend: NEXT_PUBLIC_API_URL, BETTER_AUTH_URL, BETTER_AUTH_SECRET, DATABASE_URL
   - Skill: `/kubernetes`, `/helm`

7. **Service Discovery and Networking**
   - Research: Kubernetes DNS for service-to-service communication
   - Research: CORS configuration for frontend-backend communication
   - Target: Frontend discovers backend via `http://creatorvault-backend.creatorvault.svc.cluster.local:8000`
   - Skill: `/kubernetes`, `/helm`

8. **Helm Chart Best Practices**
   - Research: Helm 4 chart structure and conventions
   - Research: Values file organization (dev vs prod)
   - Research: Template helpers and reusability
   - Research: Chart versioning strategy
   - Skill: `/helm`, `/kubernetes`
   - MCP: Context7 lookup for "Helm 4 chart best practices"

9. **Minikube LoadBalancer Configuration**
   - Research: `minikube tunnel` requirements and limitations
   - Research: Alternative: NodePort service type for simpler testing
   - Document: LoadBalancer requires tunnel running in separate terminal
   - Skill: `/kubernetes`

10. **Docker Image Optimization**
    - Research: Layer caching strategies for faster builds
    - Research: .dockerignore patterns for Next.js and FastAPI
    - Research: Multi-stage build optimization
    - Target: Frontend <300MB, Backend <800MB
    - Skill: `/docker-containerization`
    - MCP: Context7 lookup for "Docker multi-stage build optimization"

### Unknowns to Resolve

- [ ] Frontend Dockerfile structure and base image selection
- [ ] Backend port configuration mechanism (ENV var vs CMD arg)
- [ ] Frontend health endpoint implementation approach
- [ ] Init container migration script location and execution
- [ ] Resource requests/limits values (need to revise spec)
- [ ] Complete environment variable inventory
- [ ] Service discovery DNS naming convention
- [ ] Helm chart dependency management (umbrella chart vs separate)
- [ ] Minikube tunnel vs NodePort decision
- [ ] Image registry strategy (local vs remote)

## Phase 1: Design & Contracts

### Deliverables

1. **data-model.md**: Kubernetes resource model
   - Namespace: creatorvault
   - Deployments: frontend, backend
   - Services: frontend (LoadBalancer), backend (ClusterIP)
   - ConfigMaps: frontend-config, backend-config
   - Secrets: backend-secrets, shared-secrets
   - InitContainers: backend-migrations
   - Probes: liveness, readiness, startup

2. **contracts/**: Kubernetes manifests and Helm charts
   - Frontend Helm chart with all templates
   - Backend Helm chart with all templates
   - Values files for dev and prod environments
   - Namespace manifest
   - Example secret templates

3. **quickstart.md**: Deployment guide
   - Prerequisites installation
   - Minikube setup
   - Secret creation
   - Helm chart installation
   - Verification steps
   - Troubleshooting guide

### Skills to Use

- `/docker-containerization` - Docker image creation and optimization
- `/helm` - Helm chart development and best practices
- `/kubernetes` - Kubernetes manifest creation and deployment
- `/nextjs16` - Next.js configuration for Docker
- `/scaffolding-fastapi` - FastAPI Docker optimization
- `/database-schema-sqlmodel` - Migration strategy
- `/fetching-library-docs` - Context7 MCP for documentation

## Phase 2: Implementation (via /sp.tasks)

*Tasks will be generated by `/sp.tasks` command after plan approval*

### Expected Task Categories

1. **Docker Image Creation** (P1)
   - Create frontend Dockerfile with multi-stage build
   - Optimize backend Dockerfile for configurable port
   - Create .dockerignore files
   - Add frontend health endpoint

2. **Helm Chart Development** (P1)
   - Create frontend Helm chart structure
   - Create backend Helm chart structure
   - Implement ConfigMap templates
   - Implement Secret templates
   - Configure init containers for migrations

3. **Kubernetes Configuration** (P1)
   - Create namespace manifest
   - Configure service networking
   - Set up health probes
   - Configure resource requests/limits

4. **Deployment Automation** (P2)
   - Create deployment scripts
   - Create secret setup scripts
   - Create verification scripts
   - Write deployment documentation

5. **Testing & Validation** (P1)
   - Test Docker builds
   - Test Helm chart installation
   - Verify end-to-end functionality
   - Test rolling updates

6. **AIOps Integration** (P3)
   - Document Docker AI usage
   - Document kubectl-ai usage
   - Document Kagent usage

## Risks & Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Frontend Dockerfile complexity | High | Medium | Use proven Next.js standalone patterns, reference Context7 docs |
| Backend port configuration breaks existing deployments | High | Low | Make port configurable with sensible defaults, test both HF Spaces and K8s |
| Database migration failures in init containers | High | Medium | Implement retry logic, proper error handling, rollback capability |
| Resource exhaustion in Minikube | High | Medium | Document minimum Minikube resources, provide resource limit guidelines |
| LoadBalancer service not working | Medium | Low | Document `minikube tunnel` requirement, provide NodePort alternative |
| Environment variable misconfiguration | High | Medium | Create comprehensive .env.example, validation scripts, clear documentation |
| Service discovery failures | Medium | Low | Test DNS resolution, document CORS configuration, provide troubleshooting guide |
| Image size exceeds targets | Medium | Medium | Implement aggressive layer caching, use Alpine base images, optimize dependencies |

## Success Criteria

- [ ] Frontend Dockerfile builds successfully (<300MB)
- [ ] Backend Dockerfile builds successfully (<800MB) with configurable port
- [ ] Frontend health endpoint responds with 200 OK
- [ ] Helm charts pass `helm lint` validation
- [ ] All pods reach Running state within 2 minutes
- [ ] Frontend accessible via LoadBalancer service
- [ ] Backend API responds to health checks
- [ ] Database migrations run successfully in init container
- [ ] End-to-end authentication flow works
- [ ] Chatbot functionality operates correctly
- [ ] Configuration changes apply via Helm upgrade
- [ ] Deployment can be torn down and redeployed
- [ ] All 15 user scenarios pass acceptance criteria
- [ ] All 20 success criteria from spec.md validated

## Next Steps

1. **User Review**: Review this plan for approval
2. **Phase 0 Execution**: Generate research.md with findings from research tasks
3. **Phase 1 Execution**: Generate data-model.md, contracts/, and quickstart.md
4. **Agent Context Update**: Run update-agent-context.sh to add Kubernetes/Helm/Docker technologies
5. **Task Generation**: Run `/sp.tasks` to generate actionable task list
6. **Implementation**: Execute tasks in priority order
7. **Validation**: Verify all success criteria
8. **PHR Creation**: Document this planning session
9. **ADR Consideration**: Evaluate if architectural decisions warrant ADR documentation

---

**Plan Status**: 📋 DRAFT - Awaiting user approval
**Next Command**: `/sp.tasks` (after plan approval)
**Estimated Complexity**: Medium-High (new infrastructure layer, multiple unknowns)
**Estimated Duration**: Not estimated per constitution (no time estimates)
