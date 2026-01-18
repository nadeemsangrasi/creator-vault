# Quickstart: MCP-Powered Chatbot Backend

## Overview

This guide provides instructions for setting up and running the MCP-powered chatbot backend for CreatorVault. The system provides streaming chat capabilities with AI-powered tools for content idea management.

## Prerequisites

- Python 3.13+
- uv package manager
- Docker and Docker Compose
- PostgreSQL (local installation or Neon Serverless account)
- Better Auth account (for authentication)

## Environment Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd creator-vault
```

### 2. Set Up Backend Environment

```bash
cd backend
uv sync --dev
```

### 3. Configure Environment Variables

Create a `.env` file in the `backend` directory:

```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/creatorvault
NEON_DATABASE_URL=<your-neon-db-url>  # Optional, for Neon Serverless

# Better Auth Configuration
BETTER_AUTH_SECRET=<your-better-auth-secret>
BETTER_AUTH_URL=http://localhost:3000

# OpenAI Configuration
OPENAI_API_KEY=<your-openai-api-key>

# OpenRouter Configuration
OPENROUTER_API_KEY=<your-openrouter-api-key>

# MCP Server Configuration
MCP_SERVER_PORT=8001
MCP_SERVER_HOST=localhost

# Rate Limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=10
RATE_LIMIT_WINDOW_SECONDS=60

# Content Size Limits
MAX_MESSAGE_CONTENT_SIZE=32768  # 32KB in bytes

# Tool Invocation Timeout
MCP_TOOL_TIMEOUT_SECONDS=30
```

## Database Setup

### 1. Start Database

Using Docker:

```bash
docker-compose up postgres -d
```

Or use your preferred PostgreSQL setup.

### 2. Run Migrations

```bash
cd backend
uv run alembic upgrade head
```

## Installation

### 1. Install Dependencies

```bash
cd backend
uv sync --dev
```

### 2. Install Additional Dependencies for Chatbot Features

```bash
uv add openai mcp-sdk python-multipart
```

## Running the Service

### 1. Start the Main API Server

```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

### 2. Start the MCP Server (in a separate terminal)

```bash
cd backend
uv run python -m app.agents.mcp_server
```

### 3. Verify Services Are Running

- Main API: http://localhost:8000
- MCP Server: http://localhost:8001
- API Documentation: http://localhost:8000/docs

## API Endpoints

### Chat Endpoints

#### POST `/api/v1/chat/stream`
Initiates a streaming chat conversation with the AI agent.

**Headers**:
- `Authorization: Bearer <jwt_token>` (required)
- `Content-Type: application/json`

**Request Body**:
```json
{
  "message": "Your message here",
  "session_id": "optional session id",
  "model": "optional model override (e.g., 'openai/gpt-4')"
}
```

**Response**: Server-Sent Events (SSE) stream with tokens.

#### POST `/api/v1/chat/sessions`
Creates a new chat session.

**Headers**:
- `Authorization: Bearer <jwt_token>` (required)
- `Content-Type: application/json`

**Request Body**:
```json
{
  "title": "Session title",
  "description": "Optional description"
}
```

**Response**:
```json
{
  "id": "session-uuid",
  "user_id": "user-uuid",
  "title": "Session title",
  "description": "Optional description",
  "created_at": "2026-01-12T10:00:00Z",
  "updated_at": "2026-01-12T10:00:00Z",
  "is_active": true
}
```

#### GET `/api/v1/chat/sessions`
Lists user's chat sessions.

**Headers**:
- `Authorization: Bearer <jwt_token>` (required)

**Query Parameters**:
- `limit`: Number of sessions to return (default: 20)
- `offset`: Offset for pagination (default: 0)

#### GET `/api/v1/chat/sessions/{session_id}/messages`
Gets messages for a specific session.

**Headers**:
- `Authorization: Bearer <jwt_token>` (required)

**Query Parameters**:
- `limit`: Number of messages to return (default: 50)
- `offset`: Offset for pagination (default: 0)

## MCP Tools

The following MCP tools are available for the AI agent:

### Idea Management Tools
- `create_idea`: Creates a new content idea
- `get_ideas`: Retrieves user's content ideas
- `update_idea`: Updates an existing idea
- `delete_idea`: Deletes an idea
- `search_ideas`: Searches ideas by keywords

### Tool Usage in Chat
When the AI agent detects that a tool is needed, it will automatically invoke the appropriate MCP tool and incorporate the results into its response.

## Testing

### Run Backend Tests

```bash
cd backend
uv run pytest
```

### Run Chat-Specific Tests

```bash
cd backend
uv run pytest tests/test_chat.py
uv run pytest tests/test_agents/
```

## Development

### Adding New MCP Tools

1. Create a new tool in `backend/app/agents/tools/`
2. Register the tool with the MCP server in `backend/app/agents/mcp_server.py`
3. Update the agent's tool configuration if needed

### Modifying Database Schema

1. Update the SQLModel models in `backend/app/models/`
2. Generate a migration:
   ```bash
   cd backend
   uv run alembic revision --autogenerate -m "description of changes"
   ```
3. Review and run the migration:
   ```bash
   uv run alembic upgrade head
   ```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CHAT_MAX_TOKENS` | Maximum tokens for chat responses | 2048 |
| `CHAT_TEMPERATURE` | Temperature for response generation | 0.7 |
| `MCP_TOOL_TIMEOUT_SECONDS` | Timeout for MCP tool invocations | 30 |
| `MAX_MESSAGE_CONTENT_SIZE` | Max size of message content (bytes) | 32768 |
| `RATE_LIMIT_REQUESTS_PER_MINUTE` | Requests allowed per minute per user | 10 |

### Performance Tuning

- Adjust PostgreSQL connection pool settings based on expected load
- Monitor token streaming latency and adjust network buffers if needed
- Configure appropriate timeout values for MCP tools based on expected execution time

## Troubleshooting

### Common Issues

#### Streaming Not Working
- Check that the client supports Server-Sent Events
- Verify the `Content-Type` header is set correctly
- Ensure the response is not being buffered by a proxy

#### MCP Tools Not Available
- Verify the MCP server is running and accessible
- Check that tools are properly registered
- Confirm authentication tokens are valid

#### Database Connection Issues
- Verify database credentials in `.env`
- Check that the database server is running
- Ensure firewall rules allow connections

### Logging

Logs are written to stdout in JSON format. Look for structured logs with fields like `level`, `message`, `timestamp`, and `context`.

## Deployment

### Docker Deployment

Build the backend service:

```bash
docker build -t creatorvault-backend -f backend/Dockerfile .
```

Run with Docker Compose:

```bash
docker-compose -f docker-compose.prod.yml up -d
```

### Scaling Considerations

- The chat service is stateless and can be scaled horizontally
- MCP tools may require sticky sessions depending on implementation
- Database connection pooling should be adjusted based on instance count
- Consider using Redis for distributed rate limiting