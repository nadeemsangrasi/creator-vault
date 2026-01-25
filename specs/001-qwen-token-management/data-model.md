# Data Model: Qwen API Token Management System

## Token Entity

### Fields
- `id` (INTEGER, PRIMARY KEY, AUTOINCREMENT) - Unique identifier for token record
- `access_token` (TEXT, NOT NULL) - The OAuth2 access token string
- `refresh_token` (TEXT, NOT NULL) - The OAuth2 refresh token string (encrypted at rest)
- `token_type` (TEXT, DEFAULT 'Bearer') - Token type as returned by OAuth2 flow
- `expires_in` (INTEGER) - Duration in seconds that the access token is valid
- `scope` (TEXT) - OAuth2 scope granted to the token
- `resource_url` (TEXT) - Resource server URL if specified
- `expiry_date` (INTEGER) - Unix timestamp (milliseconds) when access token expires
- `created_at` (TIMESTAMP, DEFAULT CURRENT_TIMESTAMP) - When token record was created
- `updated_at` (TIMESTAMP, DEFAULT CURRENT_TIMESTAMP) - When token record was last updated

### Constraints
- Only one active token record should exist (enforced by application logic)
- `access_token` and `refresh_token` must not be null
- `expiry_date` must be in the future when record is valid

### Relationships
- Standalone entity with no foreign key relationships
- Singleton pattern enforced by application logic (only latest token stored)

### Validation Rules
- `expires_in` must be positive integer
- `expiry_date` must be greater than current timestamp
- `access_token` length must be within OAuth2 standard limits
- `refresh_token` must exist and be valid format

## State Transitions
1. **Initial State**: No token record exists
2. **Token Acquisition**: New token record created during initial refresh
3. **Valid State**: Token record exists with `expiry_date` in future
4. **Expiry State**: Token record exists but `expiry_date` in past (triggers refresh)
5. **Refresh State**: Token record updated with new token data
6. **Invalid State**: Token record exists but refresh failed (error handling)

## Indexes
- Primary key index on `id`
- Potential index on `expiry_date` for efficient expiry checking (if needed for large datasets)

## SQL Schema
```sql
CREATE TABLE qwen_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    access_token TEXT NOT NULL,
    refresh_token TEXT NOT NULL,
    token_type TEXT DEFAULT 'Bearer',
    expires_in INTEGER,
    scope TEXT,
    resource_url TEXT,
    expiry_date INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Ensure only one token record exists (application enforced)
-- Create index for expiry checking if needed
-- CREATE INDEX idx_qwen_tokens_expiry ON qwen_tokens(expiry_date);
```