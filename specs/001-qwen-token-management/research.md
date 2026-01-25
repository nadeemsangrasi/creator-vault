# Research: Qwen API Token Management System

## Decision: Token Storage Mechanism
**Rationale:** SQLite database was chosen for token storage to maintain consistency with the CreatorVault architecture while providing durable storage that survives system restarts. This approach aligns with the single-instance deployment constraint and avoids the complexity of external services for a simple key-value use case.

**Alternatives considered:**
- In-memory storage: Would lose tokens on restart
- External Redis/PostgreSQL: Overkill for single tenant token storage
- Environment variables: Not persistent and less secure

## Decision: Token Refresh Scheduler
**Rationale:** APScheduler with background scheduler was selected as the most appropriate solution for periodic token refresh. It provides reliable interval-based scheduling, supports graceful shutdown, and integrates well with Python applications. The 30-minute interval ensures tokens are refreshed well before the 1-hour threshold.

**Alternatives considered:**
- Cron jobs: Less portable and harder to manage within the application lifecycle
- Manual refresh on demand: Could lead to service interruptions during peak usage
- Event-driven refresh: More complex than needed for time-based token expiration

## Decision: Token-Aware Agent Wrapper
**Rationale:** A wrapper/factory pattern was chosen to ensure agents always receive valid tokens without modifying existing agent creation logic. This approach provides transparent token management while maintaining compatibility with the OpenAI Agent SDK patterns used in CreatorVault.

**Alternatives considered:**
- Modifying agent SDK directly: Would break compatibility and create maintenance burden
- Global token state: Would create race conditions and concurrency issues
- Direct token injection: Would require extensive refactoring of agent code

## Decision: Concurrency Handling
**Rationale:** SQLite's WAL mode with proper connection handling was selected to manage concurrent access safely. With the 100 concurrent invocation requirement, this approach provides adequate performance while maintaining data integrity during token refresh operations.

**Alternatives considered:**
- Connection pooling: May introduce deadlocks with write operations
- Distributed locks: Unnecessary complexity for single-instance deployment
- Memory caching with SQLite backup: Adds complexity without significant benefit

## Decision: Error Handling and Resilience
**Rationale:** Exponential backoff with max interval was chosen for handling API outages, ensuring the system remains operational during temporary Qwen API issues. The 5-second timeout for token refresh during agent requests balances responsiveness with reliability.

**Alternatives considered:**
- Fixed retry intervals: Could overwhelm API during extended outages
- Immediate failure: Would break agent functionality during temporary issues
- Aggressive timeouts: Could cause unnecessary failures during slow responses