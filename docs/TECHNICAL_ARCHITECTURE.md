# Technical Architecture

## Folder structure

`app/main.py` wires the FastAPI application. `app/core/` contains configuration, security, permissions, middleware, rate limits, audit logging, and response handling. `app/db/` owns SQLAlchemy setup and first-run initialization. `app/users/` owns user auth and profile/admin user routes. `app/access/` owns roles, groups, permissions, and defaults. `app/generator/` validates JSON schemas and writes generated CRUD files into `app/generated/`. `app/custom/` is reserved for project-specific endpoints.

## App layers

Routers receive validated Pydantic payloads, services perform database operations, SQLAlchemy models define persistence, and permission dependencies protect routes. Settings come from `.env` through `pydantic-settings`.

## Database models

Core models are `User`, `Role`, `Group`, and `Permission`. Users have many roles and groups. Groups have many roles. Roles have many permissions. Generated entities are SQLAlchemy models written into `app/generated/models.py`.

## Authentication flow

Users log in with email and password. Passwords are verified with Argon2. Successful login returns a JWT containing user id, email, expiration, and `token_version`. Authenticated dependencies reject inactive users and stale token versions.

## Authorization flow

Routes use reusable dependencies such as `require_permission`, `require_role`, `require_group`, and `require_superuser`. Permissions come from direct user roles and roles inherited through groups.

## Generated CRUD architecture

The generator validates JSON with Pydantic models, writes Python files, initializes database tables through SQLAlchemy metadata, creates generated permissions, and assigns them to schema-listed roles.

## Custom endpoint pattern

Use `create_secure_router` in `app/custom/`. Custom routers are registered in `app/custom/routers.py` and loaded automatically by `app/main.py`.

```python
router = create_secure_router(
    prefix="/custom/example",
    tags=["custom-example"],
    permission="custom:example:read",
)
```

This pattern applies global `.env` security middleware to the endpoint and adds permission-based access control at router level.

## Service scripts

Scripts read `.env`. If a systemd service exists, they use it. Otherwise they manage a local uvicorn process through `run/server.pid` and `logs/server.log`.

## Update mechanism

`scripts/update.sh` requires Git, clean working tree, and a customization branch. It fetches and merges `origin/develop` without force reset or automatic discard.
