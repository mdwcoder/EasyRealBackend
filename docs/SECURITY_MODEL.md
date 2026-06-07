# Security Model

Passwords are hashed with Argon2 and never logged. Password changes require the current password, validate strength, hash the new password, and increment `token_version`.

JWT access tokens expire according to `.env`. Tokens include the user id, email, expiration, and `token_version`; stale tokens are rejected.

Rate limits are configurable in `.env`: login and registration are stricter than general API traffic. Admin routes use an additional admin limit.

CORS origins and trusted hosts come from `.env`. A configured public domain is added to trusted hosts, but DNS is never changed automatically.

Middleware adds security headers and rejects oversized requests. Sensitive actions emit audit logs without secret values.

Additional `.env` security switches:

- `SECURITY_HEADERS_ENABLED`: enables standard defensive headers.
- `HSTS_ENABLED`: adds `Strict-Transport-Security`; enable only when HTTPS is correctly deployed.
- `CONTENT_SECURITY_POLICY_ENABLED` and `CONTENT_SECURITY_POLICY`: control CSP.
- `FORCE_HTTPS`: rejects plain HTTP unless the request arrives through HTTPS or `X-Forwarded-Proto: https`.
- `BLOCK_SUSPICIOUS_PATHS`: blocks common probes such as `.env`, `.git`, `wp-admin`, and path traversal attempts.
- `ALLOWED_HTTP_METHODS`: limits accepted HTTP methods.
- `ADMIN_IP_ALLOWLIST_ENABLED` and `ADMIN_IP_ALLOWLIST`: restrict `/admin` routes by client IP.
- `DOCS_ENABLED`: can disable `/docs`, `/redoc`, and `/openapi.json`.
- `LOGIN_LOCKOUT_ENABLED`: temporarily locks an email/IP pair after repeated failed login attempts.
- `PASSWORD_*`: controls minimum password length and required character classes.
- `PRODUCTION_REQUIRE_STRONG_SECRET`: refuses to start in production/VPS mode with a weak secret.

Default roles, groups, and permissions provide a simple access model. Admin endpoints require admin permissions. Generated endpoints require generated entity permissions such as `generated:products:update`.

Risks and limitations: in-memory rate limiting resets on restart and is process-local. SQLite is suitable for quick start and small deployments, while larger VPS deployments should consider PostgreSQL. TLS should be handled by a reverse proxy.

The login lockout and rate limiter are in-memory in v1. For multi-process or multi-server deployments, replace them with Redis or another shared store.
