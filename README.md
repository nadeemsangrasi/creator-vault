# CreatorVault: AI-Powered Content Idea Manager

> **A privacy-first, full-stack platform with MCP-powered AI chatbot for content creators to capture ideas, organize drafts, and leverage intelligent assistance for brainstorming.**

![Project Status](https://img.shields.io/badge/Status-Phase_4:_Kubernetes-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Tech Stack](https://img.shields.io/badge/Stack-Next.js_16_|_FastAPI_|_MCP_|_OpenAI_Agent_SDK-purple)

## 📖 Overview

CreatorVault is a production-ready, full-stack web application designed to manage the creative workflow from initial spark to published content. Built with modern technologies and AI integration, it provides:

- **Privacy-First Architecture**: Your ideas remain yours, with encrypted storage and secure authentication
- **Content Lifecycle Management**: Track ideas through stages (Idea → Outline → Draft → Published)
- **AI-Powered Chatbot**: Integrated MCP (Model Context Protocol) server with OpenAI Agent SDK for intelligent content assistance
- **Real-Time Streaming**: Server-Sent Events (SSE) for token-by-token AI responses
- **Modern Web Interface**: Responsive 2026-style UI with kinetic typography and anticipatory UX
- **Spec-Driven Development**: Built entirely from specification-first principles

This project demonstrates a sophisticated architecture combining Next.js 16, FastAPI, Better Auth, MCP servers, and AI agents for a seamless content creation experience.

---

## 🚀 Key Features

### Core Functionality
- ✅ **User Authentication**: Better Auth with JWT tokens, Google/GitHub OAuth
- ✅ **Idea Management**: CRUD operations with stages, priorities, tags, and due dates
- ✅ **Content Lifecycle**: Track ideas from spark to publication
- ✅ **Rich Text Support**: Comprehensive notes with markdown support

### AI-Powered Features
- 🤖 **Intelligent Chatbot**: OpenAI Agent SDK with Qwen API integration
- 🔧 **MCP Tool Integration**: AI can create, read, update, and delete ideas via authenticated tools
- 📡 **Real-Time Streaming**: Token-by-token response display with SSE
- 🎯 **Tool Execution Tracking**: Visual indicators for MCP tool invocations
- 💬 **Session Management**: Persistent chat history with multiple conversations
- 🔐 **Secure Tool Access**: User-scoped MCP tools with JWT verification

### Technical Excellence
- 🎨 **Modern UI**: 18 shadcn/ui components with Framer Motion animations
- 🔒 **Type Safety**: TypeScript frontend + Pydantic v2 backend
- 🗄️ **Database**: Neon Serverless PostgreSQL with Alembic migrations
- 🐳 **Containerization**: Docker-ready with multi-stage builds for Hugging Face Spaces
- 📊 **API Documentation**: Auto-generated OpenAPI/Swagger docs
- 🧪 **Testing Ready**: Pytest backend + Jest frontend setup

---

## 🛠 Tech Stack

### Frontend (`/frontend`)
- **Framework**: Next.js 16.1.1 (App Router, React Server Components)
- **Language**: TypeScript 5+ (strict mode)
- **UI Library**: React 19.2.3
- **Styling**: Tailwind CSS 4 + shadcn/ui (18 components)
- **Animation**: Framer Motion 12.25.0
- **State Management**: Zustand 5.0.10 + SWR 2.3.8
- **Authentication**: Better Auth 1.4.10 with Drizzle ORM 0.45.1
- **Forms**: React Hook Form 7.54.2 + Zod validation
- **HTTP Client**: Axios 1.7.9

### Backend (`/backend`)
- **Framework**: FastAPI 0.128.0
- **Language**: Python 3.13+ (managed by `uv` package manager)
- **Database**: Neon Serverless PostgreSQL
- **ORM**: SQLModel 0.0.31 (Pydantic v2 + SQLAlchemy)
- **Database Driver**: psycopg 3.3.2 (async)
- **Migrations**: Alembic 1.18.0
- **Authentication**: PyJWT 2.10.1 + python-jose 3.3.0
- **Logging**: structlog 25.5.0

### AI & MCP Integration
- **Agent Framework**: OpenAI Agent SDK 0.7.0
- **LLM Provider**: Qwen API (qwen3-coder-plus model)
- **MCP Protocol**: mcp 1.26.0 + fastmcp 2.14.4
- **Token Management**: APScheduler 3.10.4 + SQLite persistence
- **Streaming**: Server-Sent Events (SSE)

### Infrastructure & Tools
- **Containerization**: Docker + Docker Compose
- **Package Management**: npm (frontend) + uv (backend)
- **Development**: Claude Code + Spec-Kit Plus
- **API Documentation**: OpenAPI (Swagger) + ReDoc
- **Target Platform**: Hugging Face Spaces (Docker mode)

---

## 🏗 Architecture Overview

### System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js 16)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Chat Widget  │  │ Idea Manager │  │ Auth Pages   │          │
│  │ (Floating)   │  │ (CRUD UI)    │  │ (Better Auth)│          │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘          │
│         │                  │                  │                  │
│         └──────────────────┴──────────────────┘                  │
│                            │                                     │
│                    ┌───────▼────────┐                           │
│                    │  API Client    │                           │
│                    │  (Axios + JWT) │                           │
│                    └───────┬────────┘                           │
└────────────────────────────┼──────────────────────────────────┘
                             │ HTTPS + JWT Bearer Token
┌────────────────────────────▼──────────────────────────────────┐
│                      Backend (FastAPI)                         │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │                    API Endpoints                          │ │
│  │  /api/v1/chat/stream  │  /api/v1/ideas  │  /health       │ │
│  └──────┬───────────────────────┬───────────────────────────┘ │
│         │                       │                              │
│  ┌──────▼───────┐        ┌──────▼──────┐                      │
│  │ Chat Service │        │ Idea Service│                      │
│  │ (SSE Stream) │        │ (CRUD Logic)│                      │
│  └──────┬───────┘        └──────┬──────┘                      │
│         │                       │                              │
│  ┌──────▼───────────────────────▼──────┐                      │
│  │      PostgreSQL (Neon)              │                      │
│  │  - chat_sessions  - ideas           │                      │
│  │  - chat_messages  - users           │                      │
│  │  - mcp_tool_invocations             │                      │
│  └─────────────────────────────────────┘                      │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │              MCP Server (FastMCP)                         │ │
│  │  Mounted at: /mcp/mcp                                     │ │
│  │  ┌────────────────────────────────────────────────────┐  │ │
│  │  │  MCP Tools (JWT Authenticated)                     │  │ │
│  │  │  - create_idea    - list_ideas                     │  │ │
│  │  │  - get_idea       - update_idea                    │  │ │
│  │  │  - delete_idea                                     │  │ │
│  │  └────────────────────────────────────────────────────┘  │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │           ChatAgent (OpenAI Agent SDK)                    │ │
│  │  - Qwen API Integration (qwen3-coder-plus)               │ │
│  │  - Token Management (SQLite + APScheduler)               │ │
│  │  - MCP Server Connection                                 │ │
│  │  - Streaming Response Generation                         │ │
│  └──────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Authentication Flow

```
1. User signs in via Better Auth (email/password or OAuth)
2. JWT token stored in httpOnly cookie
3. Frontend extracts token for API calls
4. Backend verifies JWT signature and extracts user_id
5. MCP server receives JWT in Authorization header
6. Custom BetterAuthTokenVerifier validates token
7. User-scoped tools access only user's data
```

### Chat Streaming Flow

```
1. User sends message → Frontend POST /api/v1/chat/stream
2. Backend validates JWT → extracts user_id
3. Backend creates/retrieves chat session
4. Backend saves user message to PostgreSQL
5. Backend connects to MCP server with auth headers
6. Backend creates ChatAgent with MCP tools
7. Agent streams response via OpenAI Agent SDK
8. MCP tools invoked as needed (create_idea, list_ideas, etc.)
9. Backend streams SSE events:
   - token: Individual tokens from LLM
   - tool_call: Tool execution started
   - tool_result: Tool execution completed
   - completion: Stream finished
10. Frontend displays tokens in real-time
11. Frontend shows tool execution indicators
12. Backend saves assistant message to PostgreSQL
```

---

## 📂 Project Structure

```
full-stack-creator-vault/
├── frontend/                          # Next.js 16 Application
│   ├── src/
│   │   ├── app/                       # App Router Pages
│   │   │   ├── (protected)/           # Authenticated Routes
│   │   │   │   ├── chat/              # Chat Interface
│   │   │   │   ├── dashboard/         # Dashboard
│   │   │   │   └── ideas/             # Idea Management
│   │   │   ├── api/                   # API Routes (Better Auth)
│   │   │   ├── signin/                # Sign In Page
│   │   │   └── signup/                # Sign Up Page
│   │   ├── components/                # React Components
│   │   │   ├── ui/                    # shadcn/ui (18 components)
│   │   │   ├── chat/                  # Chat UI (7 components)
│   │   │   │   ├── chat-interface.tsx
│   │   │   │   ├── floating-chat-widget.tsx
│   │   │   │   ├── message-display.tsx
│   │   │   │   ├── input-composer.tsx
│   │   │   │   ├── mcp-tool-indicator.tsx
│   │   │   │   └── session-sidebar.tsx
│   │   │   ├── auth/                  # Auth Forms
│   │   │   ├── ideas/                 # Idea Management
│   │   │   └── layout/                # Layout Components
│   │   ├── lib/                       # Utilities
│   │   │   ├── api/                   # Backend API Client
│   │   │   ├── auth.ts                # Better Auth Config
│   │   │   ├── auth-client.ts         # Client Auth Helpers
│   │   │   ├── store/                 # Zustand Stores
│   │   │   │   └── chat-store.ts      # Chat State Management
│   │   │   └── hooks/                 # Custom Hooks
│   │   │       └── use-chat-streaming.ts  # SSE Streaming Hook
│   │   ├── middleware.ts              # Route Protection
│   │   └── styles/                    # Global Styles
│   ├── public/                        # Static Assets
│   ├── package.json                   # Dependencies
│   ├── tsconfig.json                  # TypeScript Config
│   └── tailwind.config.ts             # Tailwind Config
│
├── backend/                           # FastAPI Application
│   ├── src/
│   │   ├── agents/                    # AI Agents
│   │   │   ├── chat_agent.py          # OpenAI Agent SDK Integration
│   │   │   ├── mcp_server.py          # FastMCP Server (20,697 bytes)
│   │   │   └── tools/                 # MCP Tools
│   │   ├── api/                       # API Routes
│   │   │   ├── deps.py                # Dependencies (JWT verification)
│   │   │   └── v1/endpoints/          # API Endpoints
│   │   │       ├── chat.py            # Streaming Chat (SSE)
│   │   │       ├── ideas.py           # Ideas CRUD
│   │   │       ├── qwen_tokens.py     # Token Management
│   │   │       ├── health.py          # Health Checks
│   │   │       └── users.py           # User Profile
│   │   ├── core/                      # Core Utilities
│   │   │   ├── config.py              # Pydantic Settings
│   │   │   ├── database.py            # Async DB Connection
│   │   │   ├── security.py            # JWT Verification
│   │   │   └── logging.py             # Structured Logging
│   │   ├── models/                    # SQLModel Schemas
│   │   │   ├── chat.py                # Chat Models
│   │   │   └── idea.py                # Idea Model
│   │   ├── repositories/              # Data Access Layer
│   │   ├── schemas/                   # Pydantic Schemas
│   │   ├── services/                  # Business Logic
│   │   │   ├── qwen_token_manager.py  # Token Management (387 lines)
│   │   │   └── chat_service.py        # Chat Service
│   │   └── middleware/                # Custom Middleware
│   ├── alembic/                       # Database Migrations
│   │   └── versions/
│   │       ├── 001_create_ideas_table.py
│   │       └── 002_add_chat_tables_clean.py
│   ├── main.py                        # FastAPI App Entry
│   ├── pyproject.toml                 # uv Dependencies
│   ├── requirements.txt               # Python Dependencies
│   ├── Dockerfile                     # Multi-Stage Build
│   ├── docker-compose.yml             # Container Orchestration
│   └── qwen_tokens.db                 # SQLite Token Storage
│
├── specs/                             # Feature Specifications
│   ├── 001-backend-api/               # Backend API Spec
│   ├── 001-chatbot-mcp/               # Chatbot MCP Spec
│   ├── 001-qwen-token-management/     # Token Management Spec
│   └── chatbot-mcp-frontend/          # Frontend Chatbot Spec
│
├── history/                           # Prompt History Records
│   ├── prompts/                       # PHRs
│   └── adr/                           # Architecture Decision Records
│
├── .claude/                           # Claude Code Skills
│   └── skills/
│
├── .specify/                          # Spec-Kit Plus
│   ├── templates/                     # SDD Templates
│   └── scripts/                       # Automation Scripts
│
├── CLAUDE.md                          # Root Project Rules
├── BACKEND_ARCHITECTURE.md            # Backend Design Doc
├── FRONTEND_ARCHITECTURE.md           # Frontend Design Doc
├── chatbot-backend-architecture.md    # Chatbot Design Doc
├── README.md                          # This File
└── docker-compose.yml                 # Full Stack Orchestration
```

---

## ⚡ Quick Start

### Prerequisites
- **Node.js** 20+ (for frontend)
- **Python** 3.13+ (for backend)
- **uv** package manager (recommended: `pip install uv`)
- **Docker Desktop** (optional, for containerized deployment)
- **PostgreSQL** (Neon Serverless or local instance)

### Environment Variables

#### Frontend (`.env.local`)
```bash
# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

# Better Auth
BETTER_AUTH_SECRET=your-secret-key-min-32-chars
DATABASE_URL=postgresql://user:password@host/database

# OAuth (Optional)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-client-secret
```

#### Backend (`.env`)
```bash
# Database
DATABASE_URL=postgresql://user:password@host/database

# Authentication
BETTER_AUTH_SECRET=your-secret-key-min-32-chars
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001

# Qwen API (for AI chatbot)
QWEN_CLIENT_ID=your-qwen-client-id
QWEN_REFRESH_TOKEN=your-qwen-refresh-token
QWEN_BASE_URL=https://portal.qwen.ai/v1
QWEN_MODEL=qwen3-coder-plus

# MCP Server
MCP_SERVER_PORT=8001

# Optional: OpenAI API (if using OpenAI instead of Qwen)
OPENAI_API_KEY=your-openai-api-key
```

### 1. Backend Setup

```bash
cd backend

# Install uv package manager (if not installed)
pip install uv

# Create virtual environment and install dependencies
uv venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv sync --dev

# Run database migrations
uv run alembic upgrade head

# Start FastAPI server
uv run uvicorn main:app --reload --port 8000
```

**Backend will be available at:**
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- MCP Server: http://localhost:8000/mcp/mcp

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

**Frontend will be available at:**
- App: http://localhost:3000
- Chat Widget: http://localhost:3000/chat

### 3. Docker Setup (Alternative)

```bash
# Build and run all services
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### 4. Kubernetes Deployment (Production)

CreatorVault includes production-ready Kubernetes deployment with Helm charts for local (Minikube) and cloud deployments.

#### Quick Start with Minikube

```bash
# 1. Start Minikube
minikube start --cpus=6 --memory=12288

# 2. Run automated deployment
./scripts/k8s/deploy-minikube.sh dev

# 3. Start tunnel (in separate terminal)
minikube tunnel

# 4. Get frontend URL
kubectl get svc creatorvault-frontend -n creatorvault

# 5. Access application
open http://<EXTERNAL-IP>:3000
```

#### Manual Kubernetes Deployment

```bash
# 1. Create namespace
kubectl apply -f k8s/helm/namespace.yaml

# 2. Create secrets
kubectl create secret generic creatorvault-backend-secret \
  --namespace creatorvault \
  --from-literal=database-url="postgresql+psycopg://..." \
  --from-literal=better-auth-secret="$(openssl rand -base64 32)"

# 3. Deploy backend with Helm
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-dev.yaml \
  --wait

# 4. Deploy frontend with Helm
helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-dev.yaml \
  --wait

# 5. Verify deployment
./scripts/k8s/verify-deployment.sh creatorvault
```

#### Cloud Deployment (GKE/EKS/AKS)

```bash
# Build and push images to registry
docker build -t registry.example.com/creatorvault-backend:v1.0.0 ./backend
docker build -t registry.example.com/creatorvault-frontend:v1.0.0 ./frontend
docker push registry.example.com/creatorvault-backend:v1.0.0
docker push registry.example.com/creatorvault-frontend:v1.0.0

# Deploy with production values
helm install creatorvault-backend ./k8s/helm/creatorvault-backend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-backend/values-prod.yaml \
  --set image.repository=registry.example.com/creatorvault-backend \
  --set image.tag=v1.0.0

helm install creatorvault-frontend ./k8s/helm/creatorvault-frontend \
  --namespace creatorvault \
  --values ./k8s/helm/creatorvault-frontend/values-prod.yaml \
  --set image.repository=registry.example.com/creatorvault-frontend \
  --set image.tag=v1.0.0
```

**Kubernetes Features:**
- ✅ Helm charts for backend and frontend
- ✅ Environment-specific configurations (dev/prod)
- ✅ Health probes (liveness, readiness, startup)
- ✅ Horizontal Pod Autoscaling (HPA)
- ✅ Resource limits and requests
- ✅ ConfigMaps and Secrets management
- ✅ Service discovery via Kubernetes DNS
- ✅ LoadBalancer for external access
- ✅ Database migration init containers
- ✅ PodDisruptionBudgets for high availability

**Documentation:**
- [Kubernetes Deployment Guide](./specs/002-kubernetes-deployment/DEPLOYMENT_GUIDE.md)
- [Minikube Setup Guide](./specs/002-kubernetes-deployment/contracts/MINIKUBE_SETUP.md)
- [Troubleshooting Guide](./specs/002-kubernetes-deployment/TROUBLESHOOTING.md)

---

## 🔌 API Documentation

### Chat API

#### Stream Chat Response (SSE)
```http
POST /api/v1/chat/stream
Authorization: Bearer <jwt-token>
Content-Type: application/json

{
  "message": "Create a new idea about AI ethics",
  "session_id": "uuid-optional",
  "model": "qwen3-coder-plus",
  "temperature": 0.7
}

Response: text/event-stream
event: token
data: {"content": "I'll"}

event: tool_call
data: {"tool": "create_idea", "status": "started"}

event: tool_result
data: {"tool": "create_idea", "result": {...}}

event: completion
data: {"message_id": "uuid"}
```

#### Chat Sessions
```http
GET    /api/v1/chat/sessions              # List sessions
POST   /api/v1/chat/sessions              # Create session
GET    /api/v1/chat/sessions/{id}         # Get session
DELETE /api/v1/chat/sessions/{id}         # Delete session
GET    /api/v1/chat/sessions/{id}/messages # Get messages
```

### Ideas API

```http
GET    /api/v1/ideas                      # List ideas (with filters)
POST   /api/v1/ideas                      # Create idea
GET    /api/v1/ideas/{id}                 # Get idea
PATCH  /api/v1/ideas/{id}                 # Update idea
DELETE /api/v1/ideas/{id}                 # Delete idea
```

**Query Parameters for List:**
- `stage`: Filter by stage (idea/outline/draft/published)
- `priority`: Filter by priority (high/medium/low)
- `search`: Search in title and notes
- `tags`: Filter by tags (comma-separated)
- `sort_by`: Sort field (created_at/updated_at/title/priority/stage)
- `sort_order`: Sort direction (asc/desc)
- `limit`: Results per page (1-100, default: 20)
- `offset`: Pagination offset (default: 0)

### MCP Server

The MCP server is mounted at `/mcp/mcp` and provides the following tools:

**Available Tools:**
- `create_idea`: Create new content ideas
- `get_idea`: Retrieve single idea by UUID
- `list_ideas`: List ideas with filtering and pagination
- `update_idea`: Update existing ideas
- `delete_idea`: Delete ideas

**Authentication:** All tools require JWT token in `Authorization` header.

---

## 🧪 Development Workflow

### Running Tests

#### Backend Tests
```bash
cd backend
uv run pytest
uv run pytest --cov=src  # With coverage
```

#### Frontend Tests
```bash
cd frontend
npm test
npm run test:watch
```

### Database Migrations

#### Create New Migration
```bash
cd backend
uv run alembic revision --autogenerate -m "description"
```

#### Apply Migrations
```bash
uv run alembic upgrade head
```

#### Rollback Migration
```bash
uv run alembic downgrade -1
```

### Code Quality

#### Backend Linting
```bash
cd backend
uv run ruff check .
uv run ruff format .
```

#### Frontend Linting
```bash
cd frontend
npm run lint
npm run lint:fix
```

### Building for Production

#### Frontend Build
```bash
cd frontend
npm run build
npm start  # Production server
```

#### Backend Build
```bash
cd backend
uv build .
```

---

## 🗺 Roadmap

| Phase | Description | Status |
|-------|-------------|--------|
| **I** | **In-Memory Console App** (Python CLI) | ✅ Completed |
| **II** | **Full-Stack Web App** (Next.js/FastAPI) | ✅ Completed |
| **III** | **AI-Powered Chatbot** (Agents & MCP) | ✅ Completed |
| **IV** | **Local Kubernetes** (Minikube + Helm) | ✅ Completed |
| **V** | **Cloud Deployment** (DOKS + Kafka/Dapr) | 📅 Planned |

### Phase III Achievements ✅
- ✅ OpenAI Agent SDK integration with Qwen API
- ✅ FastMCP server with 5 authenticated tools
- ✅ Real-time streaming chat with SSE
- ✅ Token management with automatic refresh
- ✅ Chat session persistence
- ✅ Tool execution tracking
- ✅ Floating chat widget
- ✅ Better Auth JWT verification for MCP tools

### Phase IV Achievements ✅
- ✅ Multi-stage Docker builds for frontend and backend
- ✅ Production-ready Helm charts with templates
- ✅ Environment-specific configurations (dev/prod)
- ✅ Health probes (liveness, readiness, startup)
- ✅ Horizontal Pod Autoscaling (HPA)
- ✅ ConfigMaps and Secrets management
- ✅ Service discovery via Kubernetes DNS
- ✅ Database migration init containers
- ✅ Minikube deployment automation
- ✅ Comprehensive deployment and troubleshooting guides
- ✅ AI-assisted operations documentation (Docker AI, kubectl-ai, Kagent)

---

## 🧠 Development Philosophy

**"Spec First, Code Follows"**

Every line of code in this repository originates from a Markdown specification in the `specs/` folder. We use AI agents (Claude Code) to implement features strictly according to these specs.

### Spec-Driven Development Process

1. **Define**: Write a detailed spec in `specs/<feature>/spec.md`
2. **Plan**: Create implementation plan in `specs/<feature>/plan.md`
3. **Task**: Break down into tasks in `specs/<feature>/tasks.md`
4. **Implement**: Use AI agents to build the feature
5. **Verify**: Test against acceptance criteria
6. **Document**: Record the process in `history/prompts/`

### Key Principles

- **Clarity Over Cleverness**: Code should be self-documenting
- **Type Safety**: TypeScript + Pydantic for end-to-end type safety
- **Security First**: JWT authentication, input validation, SQL injection prevention
- **Performance**: Async operations, connection pooling, efficient queries
- **Testability**: Unit tests, integration tests, E2E tests
- **Documentation**: OpenAPI specs, inline comments, architecture docs

---

## 🤝 Contributing

This project is part of a hackathon and follows strict Spec-Driven Development principles. To contribute:

1. Review existing specs in `specs/`
2. Propose new features via spec documents
3. Follow the established architecture patterns
4. Ensure all tests pass
5. Update documentation

---

## 📚 Additional Documentation

- **Backend Architecture**: See `BACKEND_ARCHITECTURE.md`
- **Frontend Architecture**: See `FRONTEND_ARCHITECTURE.md`
- **Chatbot Design**: See `chatbot-backend-architecture.md`
- **Project Rules**: See `CLAUDE.md`
- **API Docs**: Visit http://localhost:8000/docs when running

---

## 🔒 Security

- **Authentication**: Better Auth with JWT tokens (HS256)
- **Authorization**: User-scoped data access
- **Input Validation**: Pydantic v2 schemas
- **SQL Injection**: SQLModel parameterized queries
- **XSS Protection**: React automatic escaping
- **CORS**: Configured allowed origins
- **Secrets Management**: Environment variables only

---

## 📄 License

This project is licensed under the MIT License.

---

## 🙏 Acknowledgments

- **Claude Code**: AI-powered development assistant
- **Spec-Kit Plus**: Specification-driven development framework
- **Better Auth**: Modern authentication library
- **FastMCP**: Model Context Protocol server framework
- **OpenAI Agent SDK**: AI agent orchestration
- **shadcn/ui**: Beautiful UI components

---

## 📞 Support

For issues, questions, or contributions:
- **Issues**: Open an issue on GitHub
- **Documentation**: Check `docs/` folder
- **Specs**: Review `specs/` for feature details

---

*Built with ❤️ for the "Evolution of CreatorVault" Hackathon - Dec 2025/Jan 2026*

**Tech Stack**: Next.js 16 • FastAPI • PostgreSQL • OpenAI Agent SDK • MCP • Better Auth • Docker • TypeScript • Python 3.13
