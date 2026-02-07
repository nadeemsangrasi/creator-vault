# Environment Variables Documentation

**Feature**: Phase 4: Local Kubernetes Deployment
**Purpose**: Complete reference for all environment variables required by CreatorVault application

## Overview

This document lists all environment variables required for deploying CreatorVault to Kubernetes. Variables are organized by service (frontend/backend) and sensitivity (ConfigMap vs Secret).

## Backend Environment Variables

### Database Configuration (Secret)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `DATABASE_URL` | Secret | Yes | - | PostgreSQL connection URL (async psycopg format: `postgresql+psycopg://user:pass@host:port/db`) |

### Authentication Configuration (Secret)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `BETTER_AUTH_SECRET` | Secret | Yes | - | Better Auth secret for JWT verification (HS256 algorithm) |

### API Keys (Secret)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `OPENAI_API_KEY` | Secret | No | "" | OpenAI API key for AI features |
| `OPENROUTER_API_KEY` | Secret | No | "" | OpenRouter API key for alternative LLM access |
| `QWEN_REFRESH_TOKEN` | Secret | No | "" | Qwen API refresh token for token management |

### Server Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `HOST` | ConfigMap | No | `0.0.0.0` | Server host binding |
| `PORT` | ConfigMap | No | `8000` | Server port (configurable for different environments) |
| `LOG_LEVEL` | ConfigMap | No | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) |

### CORS Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `ALLOWED_ORIGINS` | ConfigMap | Yes | `http://localhost:3000` | Comma-separated list of allowed CORS origins |

### Chat Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `CHAT_MAX_TOKENS` | ConfigMap | No | `4000` | Maximum tokens for chat responses |
| `CHAT_TEMPERATURE` | ConfigMap | No | `0.7` | Temperature for response generation (0.0-2.0) |
| `OPENAI_DEFAULT_MODEL` | ConfigMap | No | `gpt-4o` | Default model for chat |
| `OPENAI_API_TIMEOUT` | ConfigMap | No | `120` | OpenAI API timeout in seconds |

### Qwen API Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `QWEN_CLIENT_ID` | ConfigMap | No | `f0304373b74a44d2b584a3fb70ca9e56` | Qwen API client ID for OAuth2 |
| `QWEN_TOKEN_URL` | ConfigMap | No | `https://chat.qwen.ai/api/v1/oauth2/token` | Qwen API token endpoint |
| `QWEN_BASE_URL` | ConfigMap | No | `https://portal.qwen.ai/v1` | Base URL for Qwen API requests |
| `QWEN_CHECK_INTERVAL_MIN` | ConfigMap | No | `30` | Token expiry check interval (minutes) |
| `QWEN_REFRESH_THRESHOLD_MS` | ConfigMap | No | `3600000` | Refresh threshold (milliseconds) |
| `QWEN_PROXY_LIST` | ConfigMap | No | "" | Comma-separated proxy URLs |
| `MODEL` | ConfigMap | No | `qwen3-coder-plus` | Model name for Qwen API |

### OpenRouter Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `OPENROUTER_BASE_URL` | ConfigMap | No | `https://openrouter.ai/api/v1` | OpenRouter API base URL |

### MCP Server Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `MCP_SERVER_HOST` | ConfigMap | No | `0.0.0.0` | MCP server host |
| `MCP_SERVER_PORT` | ConfigMap | No | `8001` | MCP server port |
| `MCP_TOOL_TIMEOUT` | ConfigMap | No | `30` | MCP tool timeout (seconds) |

### Rate Limiting Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | ConfigMap | No | `10` | Requests per minute per user |
| `RATE_LIMIT_WINDOW_SECONDS` | ConfigMap | No | `60` | Rate limit window (seconds) |

### Content Size Limits (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `MAX_MESSAGE_CONTENT_SIZE` | ConfigMap | No | `32768` | Max message size (bytes, 32KB) |

---

## Frontend Environment Variables

### API Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | ConfigMap | Yes | - | Backend API URL (e.g., `http://creatorvault-backend.creatorvault.svc.cluster.local:8000`) |

### Authentication Configuration (Secret)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `BETTER_AUTH_URL` | ConfigMap | Yes | - | Better Auth URL (typically same as API URL) |
| `BETTER_AUTH_SECRET` | Secret | Yes | - | Better Auth secret (must match backend) |
| `DATABASE_URL` | Secret | Yes | - | Database URL for Better Auth session storage |

### Build Configuration (ConfigMap)

| Variable | Type | Required | Default | Description |
|----------|------|----------|---------|-------------|
| `NODE_ENV` | ConfigMap | No | `production` | Node environment (development, production) |

---

## Kubernetes Configuration Strategy

### ConfigMaps vs Secrets

**Use ConfigMaps for:**
- Non-sensitive configuration (ports, URLs, timeouts)
- Feature flags
- Application settings
- Public API endpoints

**Use Secrets for:**
- Database credentials
- API keys
- JWT secrets
- Authentication tokens
- Encryption keys

### Service Discovery

In Kubernetes, services can discover each other via DNS:

**Backend Service DNS:**
```
http://creatorvault-backend.creatorvault.svc.cluster.local:8000
```

**Format:**
```
http://<service-name>.<namespace>.svc.cluster.local:<port>
```

### Environment-Specific Values

Different environments (dev, staging, prod) should use different values:

**Development:**
- Lower resource limits
- Debug logging enabled
- Relaxed CORS policies
- Mock external services

**Production:**
- Higher resource limits
- INFO/WARNING logging
- Strict CORS policies
- Real external services
- SSL/TLS enforcement

---

## Example Kubernetes Secret

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: creatorvault-backend-secret
  namespace: creatorvault
type: Opaque
stringData:
  database-url: "postgresql+psycopg://user:password@neon-host.neon.tech:5432/creatorvault"
  better-auth-secret: "your-secret-key-here"
  openai-api-key: "sk-..."
```

## Example Kubernetes ConfigMap

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: creatorvault-backend-config
  namespace: creatorvault
data:
  HOST: "0.0.0.0"
  PORT: "8000"
  LOG_LEVEL: "INFO"
  ALLOWED_ORIGINS: "http://creatorvault-frontend.creatorvault.svc.cluster.local:3000"
  CHAT_MAX_TOKENS: "4000"
  CHAT_TEMPERATURE: "0.7"
```

---

## Security Best Practices

1. **Never commit secrets to version control**
2. **Use external secret management** (Sealed Secrets, External Secrets Operator, Vault)
3. **Rotate secrets regularly**
4. **Use least-privilege access** (RBAC for secret access)
5. **Encrypt secrets at rest** (Kubernetes encryption at rest)
6. **Audit secret access** (enable audit logging)
7. **Use separate secrets per environment**
8. **Validate all environment variables** at application startup

---

## Validation

Both frontend and backend should validate required environment variables at startup and fail fast if critical variables are missing.

**Backend validation** is handled by Pydantic Settings in `src/core/config.py`.

**Frontend validation** should be added to check required `NEXT_PUBLIC_*` variables.

---

## References

- [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)
- [Kubernetes ConfigMaps](https://kubernetes.io/docs/concepts/configuration/configmap/)
- [Better Auth Documentation](https://www.better-auth.com/docs)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
