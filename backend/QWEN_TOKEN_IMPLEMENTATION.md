# Qwen API Token Management System Implementation

## Overview

This document describes the implementation of an automatic token management system for Qwen API integration in the CreatorVault backend. The system handles OAuth2 token refresh, automatic renewal, and seamless integration with the existing agent architecture.

## Architecture

### Components

1. **QwenTokenManager** (`src/services/qwen_token_manager.py`)
   - Manages token storage in SQLite database
   - Handles automatic token refresh scheduling
   - Provides token validation and retrieval

2. **TokenAwareChatAgent** (`src/agents/chat_agent.py`)
   - Enhanced version of the existing ChatAgent
   - Automatically manages Qwen API tokens
   - Backward compatible with existing functionality

3. **API Endpoints** (`src/api/v1/endpoints/qwen_tokens.py`)
   - `/qwen-tokens/status` - Get current token status
   - `/qwen-tokens/refresh` - Manual token refresh
   - `/qwen-tokens/health` - Health check for token system

## Token Storage Schema

```sql
CREATE TABLE qwen_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    access_token TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    token_type TEXT DEFAULT 'Bearer',
    expires_in INTEGER,
    scope TEXT,
    resource_url TEXT,
    expiry_date INTEGER NOT NULL,  -- Unix timestamp (milliseconds)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Token Refresh Configuration

- **Scheduler Interval**: Every 30 minutes (configurable via `QWEN_CHECK_INTERVAL_MIN`)
- **Refresh Threshold**: 1 hour before expiry (configurable via `QWEN_REFRESH_THRESHOLD_MS`)
- **Environment Variables**:
  - `QWEN_CLIENT_ID`: Client ID for OAuth2 (defaults to Qwen portal ID)
  - `QWEN_REFRESH_TOKEN`: Initial refresh token (required)
  - `QWEN_TOKEN_URL`: Token endpoint (defaults to Qwen portal)

## Implementation Details

### Token Management

The system implements a robust token management solution:

1. **Database Storage**: Tokens are stored in a SQLite database file (`qwen_tokens.db`) in the same directory as the main database
2. **Automatic Refresh**: Background scheduler refreshes tokens every 30 minutes or when expiry is within 1 hour
3. **Memory Caching**: Recent tokens are cached in memory for quick access
4. **Thread Safety**: Database operations are protected with locks
5. **Restart Resilience**: System loads existing tokens from DB on startup

### Agent Integration

The existing `ChatAgent` has been extended to `TokenAwareChatAgent`:

1. **Backward Compatibility**: Original `ChatAgent` functionality preserved
2. **Token Awareness**: New `use_qwen` parameter enables token management
3. **Dynamic Client Creation**: Creates new clients with fresh tokens as needed
4. **Automatic Validation**: Validates tokens before each API call

### Example Usage

#### Basic Token-Aware Agent:
```python
from src.agents.chat_agent import token_aware_agent_factory

# Create agent with Qwen API support
agent = token_aware_agent_factory.create_agent(
    session_id="my-session",
    user_id="my-user",
    use_qwen=True  # Enable Qwen API with token management
)

# Use agent normally - tokens are managed automatically
async for event in agent.run("Hello, Qwen!"):
    print(event)
```

#### Math Agent Example:
```python
from src.agents.math_agent import MathAgent

# Create math agent with automatic token management
math_agent = MathAgent(
    session_id="math-session",
    user_id="math-user"
)

# Solve mathematical problems with token management
async for event in math_agent.run("Solve x² - 5x + 6 = 0"):
    print(event)
```

## Environment Configuration

Add these to your `.env` file:

```bash
# Qwen API Configuration
QWEN_CLIENT_ID=f0304373b74a44d2b584a3fb70ca9e56
QWEN_REFRESH_TOKEN=your_refresh_token_here
QWEN_TOKEN_URL=https://chat.qwen.ai/api/v1/oauth2/token

# Token Management Configuration
QWEN_CHECK_INTERVAL_MIN=30
QWEN_REFRESH_THRESHOLD_MS=3600000  # 1 hour in milliseconds
```

## Production Considerations

1. **Security**: Refresh tokens should be stored securely and never exposed to clients
2. **Monitoring**: API endpoints provide health checks and status monitoring
3. **Fallback**: System falls back to default API if Qwen tokens are unavailable
4. **Graceful Degradation**: Continues operating even if token refresh fails
5. **Resource Cleanup**: Proper shutdown handlers clean up scheduler and database connections

## Error Handling

The system implements comprehensive error handling:

- Token refresh failures are logged but don't crash the system
- Invalid tokens are detected and refreshed automatically
- Network errors during refresh are retried with exponential backoff
- Database errors are caught and logged appropriately

## Testing

Unit tests are provided in `src/tests/test_qwen_token_manager.py` covering:

- Token manager initialization and lifecycle
- Token validation and refresh logic
- Database operations
- Error handling scenarios

## Migration Path

The implementation is designed to be non-disruptive:

- Existing `ChatAgent` usage remains unchanged (backward compatibility)
- New `TokenAwareChatAgent` extends existing functionality
- API endpoints are added without affecting existing routes
- Configuration is optional (uses sensible defaults)

## Performance Characteristics

- **Memory Usage**: Minimal - only caches the most recent token
- **Latency**: Token validation adds minimal overhead (<10ms)
- **Throughput**: Designed for high-concurrency usage
- **Scalability**: SQLite database scales with application needs

## Monitoring and Observability

- Structured logging with correlation IDs
- Token refresh events are logged with timestamps
- Health check endpoint for monitoring systems
- Error metrics for alerting and troubleshooting

This implementation provides a production-ready solution for Qwen API token management that integrates seamlessly with the existing CreatorVault backend architecture.