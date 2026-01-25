# API Contract: Qwen Token Management System

## Base Path
`/api/v1/token`

## Endpoints

### GET /health/token
**Description**: Check the status of the current token

**Authentication**: None (public endpoint, minimal information returned)

**Response**:
```json
{
  "status": "valid|expired|missing",
  "expires_at": "ISO 8601 timestamp (nullable)",
  "last_refresh_attempt": "ISO 8601 timestamp",
  "is_refresh_needed": true|false,
  "refresh_threshold_hours": 1
}
```

**Success Response (200)**:
- Token status information without exposing sensitive token data

**Error Responses**:
- 500: Internal server error (database connectivity issues)

### POST /admin/token/refresh
**Description**: Manually trigger a token refresh (admin only)

**Authentication**: Admin/Bearer token required

**Request Body**:
```json
{
  "force_refresh": true|false
}
```

**Response**:
```json
{
  "success": true|false,
  "message": "Human-readable status message",
  "new_expiry": "ISO 8601 timestamp (nullable)",
  "previous_expiry": "ISO 8601 timestamp (nullable)"
}
```

**Success Response (200)**:
- Token refresh initiated successfully

**Error Responses**:
- 401: Unauthorized
- 403: Forbidden
- 422: Validation error
- 500: Internal server error

### GET /admin/token/status
**Description**: Get detailed token status (admin only)

**Authentication**: Admin/Bearer token required

**Response**:
```json
{
  "has_valid_token": true|false,
  "access_token_expires_at": "ISO 8601 timestamp (nullable)",
  "access_token_ttl_seconds": 0|positive integer,
  "last_refresh_attempt": "ISO 8601 timestamp",
  "last_successful_refresh": "ISO 8601 timestamp (nullable)",
  "total_refresh_attempts": 0|positive integer,
  "failed_refresh_attempts": 0|positive integer,
  "next_scheduled_refresh": "ISO 8601 timestamp (nullable)"
}
```

**Success Response (200)**:
- Detailed token status information

**Error Responses**:
- 401: Unauthorized
- 403: Forbidden
- 500: Internal server error

## Error Response Format
All error responses follow the standard format:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": "Additional error details (nullable)"
  }
}
```

## Common Error Codes
- `TOKEN_REFRESH_FAILED`: Unable to refresh token with Qwen API
- `DATABASE_ERROR`: Issue accessing token storage
- `INVALID_REFRESH_TOKEN`: Provided refresh token is invalid
- `NETWORK_ERROR`: Network connectivity issue during refresh
- `INTERNAL_ERROR`: Unexpected internal error

## Security Considerations
- Token health endpoint does not expose sensitive token information
- Admin endpoints require proper authentication
- Refresh tokens are stored encrypted in database
- No tokens are logged in plaintext

## Rate Limiting
- Health check endpoint: Unlimited (public)
- Admin endpoints: Rate limited to prevent abuse
- Manual refresh: Limited to prevent API flooding

## Headers
- `Content-Type`: application/json
- `Authorization`: Bearer {token} (for protected endpoints)