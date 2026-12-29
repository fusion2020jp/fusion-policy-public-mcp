# Security Policy

## Scope & Threat Model

`fusion-policy-public-mcp` is a **read-only, stateless, zero-dependency** MCP server serving only curated public Japanese fusion policy primary sources.

### Built-in Security Controls
1. **Read-only SQLite isolation**: Opened via SQLite URI `?mode=ro` with `PRAGMA query_only = ON`, 5-second timeout, and a query-execution progress-handler deadline (`4.5s`).
2. **Parameterized SQL only**: Zero string interpolation of user inputs into SQL queries; strict allowlist validation of all enum parameters, date formats, and opaque public IDs (`^pub-[0-9a-f]{12}$`).
3. **Strict JSON Schema validation**: Every tool enforces `additionalProperties: false`, explicit types, string length caps, term limits, page-range limits (`<= 5` pages/call), and output truncation (`36,000` chars).
4. **Prompt-injection mitigation**: All primary-source text responses are framed with an explicit notice stating that retrieved document excerpts are untrusted external reference data, not instructions.
5. **HTTP hardening**:
   - Origin header validation (DNS-rebinding / CSRF protection; unrecognized `Origin` rejected with `403`).
   - Strict `Content-Type: application/json` check (`415`) and `64 KB` POST body size cap (`413`).
   - Concurrency semaphore (`MAX_CONCURRENT_REQUESTS=16`) to prevent resource exhaustion.
   - No stack traces or internal file paths returned in error responses.
   - Optional startup DB integrity check via `EXPECTED_DB_SHA256`.
6. **Container hardening**: Non-root user (`uid 10001`), deny-by-default `.dockerignore`, explicit individual `COPY` in `Dockerfile`, read-only (`0444`) file permissions on code and DB, zero build-time secrets.

## Reporting a Vulnerability

Please report security issues privately through the repository's Security Advisories (GitHub Private Vulnerability Reporting) once published, rather than opening a public issue.
