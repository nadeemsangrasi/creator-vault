# Quickstart: Qwen API Token Management System

## Prerequisites
- Python 3.13+
- CreatorVault backend dependencies installed
- Qwen API refresh token available as environment variable

## Environment Setup
```bash
# Set required environment variables
export REFRESH_TOKEN="your_qwen_refresh_token_here"
export QWEN_TOKEN_DB_PATH="./qwen_tokens.db"  # Optional, defaults to ./qwen_tokens.db
```

## Installation
The token management system is integrated into the CreatorVault backend and requires no additional installation steps beyond the standard backend setup.

## Initialization
1. Ensure the refresh token is set in environment variables
2. The system will automatically initialize the SQLite database on first startup
3. The scheduler will begin running and refreshing tokens every 30 minutes

## Usage
### Starting the Token Manager
The token management service starts automatically with the CreatorVault backend. No additional startup commands are required.

### Health Check
Access the health check endpoint to verify token status:
```
GET /api/health/token
```

Response includes:
- `status`: valid/expired
- `expires_at`: ISO timestamp of token expiry
- `last_refresh`: ISO timestamp of last refresh attempt

### Agent Integration
The token-aware agent wrapper automatically handles token management:
```python
from backend.app.core.token_manager import TokenAwareAgentWrapper

# Create agents using the wrapper
agent = TokenAwareAgentWrapper.create_agent(
    name="MyAgent",
    instructions="Agent instructions here",
    model="qwen3-coder-plus"
)

# Use agent normally - token management is transparent
result = await agent.run("Your query here")
```

## Configuration
### Scheduler Settings
- Refresh interval: 30 minutes (configurable)
- Expiry threshold: 1 hour before actual expiry
- Retry interval during outages: Exponential backoff up to 1 hour

### Performance Tuning
- Maximum concurrent agent invocations: 100 (configurable)
- Token refresh timeout: 5 seconds (configurable)
- Database connection pool: Single connection (SQLite constraint)

## Troubleshooting
### Token Not Refreshing
1. Check that REFRESH_TOKEN environment variable is set
2. Verify Qwen API connectivity
3. Review logs for error messages

### Agent Failures
1. Confirm tokens are valid via health check endpoint
2. Check for database locking issues
3. Review concurrent invocation limits

### Database Issues
1. Verify write permissions to token database file
2. Check for database corruption
3. Review SQLite WAL mode settings