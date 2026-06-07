# EasyRealBackend

EasyRealBackend is a VPS-oriented FastAPI backend starter. It creates a real Python backend with JWT authentication, users, roles, groups, permissions, generated CRUD endpoints from JSON schemas, secure middleware, and optional Linux service integration.

It is not a DNS manager, cloud control panel, TLS certificate manager, or a replacement for a reverse proxy. DNS records, TLS, and production proxying remain explicit deployment tasks.

## Quick start

```bash
chmod +x init.sh scripts/*.sh scripts/hidden/*.sh
./init.sh
./scripts/start.sh
./scripts/test_curl.sh
./scripts/test_security.sh
```

`init.sh` creates `.venv`, installs dependencies, creates `.env` when missing, asks for service name, host, port, domain, local/VPS mode, SQLite/PostgreSQL database configuration, optional service mode, optional firewall changes, optional schema generation, initializes the database, creates default access data, and can create the first admin user.

## Local and VPS modes

Local mode defaults to `127.0.0.1:8000`. VPS mode can bind to `0.0.0.0`, but a reverse proxy is recommended. Ports 80 and 443 require root privileges, capabilities, or a proxy. The safer default is to run internally on port 8000.

## Users and access control

Users can register, log in, update their own profile, change password, and deactivate their own account. Admins can manage users, roles, groups, and permissions.

Default roles are `superadmin`, `admin`, `manager`, `editor`, `user`, and `readonly`. Default groups are `administrators`, `managers`, `editors`, `users`, and `guests`.

## Generated endpoints

Run the generator during init or later:

```bash
.venv/bin/python -m app.generator.cli schemas/example.schema.json
```

Generated routers are written to `app/generated/` and mounted under `/generated`.

## Scripts

- `scripts/start.sh`: starts systemd service if present, otherwise starts a local uvicorn process.
- `scripts/stop.sh`: stops service or local process.
- `scripts/restart.sh`: restarts.
- `scripts/status.sh`: shows service or local process status.
- `scripts/logs.sh`: follows service journal or local logs.
- `scripts/update.sh`: safely merges `origin/develop` into the customization branch.
- `scripts/test_curl.sh`: verifies the API flow without requiring `jq`.
- `scripts/test_security.sh`: verifies security headers, trusted hosts, request size blocking, suspicious path blocking, method blocking, and login lockout.

## Build your backend from here

Use a customization branch:

```bash
git checkout -b easyreal-custom
```

This branch is local unless you push it. Put custom backend code in `app/custom/`, schemas in `schemas/`, and reviewed generated CRUD in `app/generated/`. Keep upstream starter updates coming from `develop` and merge them with `scripts/update.sh`.

Custom endpoints should use `create_secure_router` and be registered in `app/custom/routers.py`. This ensures global `.env` security middleware applies automatically and each endpoint has explicit permission checks.

Full details:

- [VPS Git deployment](VPS_GIT_DEPLOYMENT.md)
- [Developer customization](DEVELOPER_CUSTOMIZATION.md)
- [Update workflow](UPDATE_WORKFLOW.md)

## Security defaults

Passwords use Argon2. JWTs expire and include a user `token_version`, so password changes and deactivation invalidate old tokens. CORS, trusted hosts, rate limits, security headers, request size limits, and audit logs are enabled by default.

## Domain and DNS

The domain entered during init is stored in `.env` and added to trusted hosts. You must create an A record with your DNS provider pointing the domain to your VPS IP. EasyRealBackend does not modify DNS.

## Known limitations

SQLite is the v1 default. PostgreSQL can be configured during init and can optionally create a local role/database after explicit confirmation. Alembic is scaffolded, while v1 table creation uses SQLAlchemy `create_all`. Generated files are intentionally simple and should be reviewed like application code.
