# Developer Customization Guide

This project is designed so a developer can build a real backend from here while still being able to pull future EasyRealBackend updates.

## Recommended Git workflow

Keep the starter itself updateable and put your application work on a local customization branch.

Example after cloning:

```bash
git clone <your-easyrealbackend-repo-url> my-backend
cd my-backend
git checkout -b easyreal-custom
```

`easyreal-custom` is your local/backend product branch. It can be pushed to your own remote if you want backups or collaboration, but the important idea is that your custom backend work is separated from the upstream `develop` branch.

Recommended customization areas:

- `app/custom/`: custom endpoints, services, integrations, business logic.
- `schemas/`: JSON schemas for generated CRUD.
- `app/generated/`: generated CRUD files after reviewing them.
- `.env`: environment-specific settings; never commit real secrets.
- `docs/`: project-specific notes for your backend.

Avoid editing core files such as `app/core/`, `app/users/`, `app/access/`, and scripts unless you intentionally want to fork the starter behavior. Keeping custom work in `app/custom/` makes updates easier.

## Publishing a secure custom endpoint

All custom API endpoints should use `create_secure_router`. This is the project-supported way to publish custom routes with the normal security model.

Create a file such as `app/custom/orders_router.py`:

```python
from fastapi import Depends

from app.core.permissions import create_secure_router
from app.core.rate_limit import default_rate_limit

router = create_secure_router(
    prefix="/custom/orders",
    tags=["custom-orders"],
    permission="custom:orders:read",
    dependencies=[Depends(default_rate_limit)],
)


@router.get("")
def list_orders():
    return {"items": []}
```

Then register it in `app/custom/routers.py`:

```python
from app.custom.example_router import router as example_router
from app.custom.orders_router import router as orders_router

custom_routers = [
    example_router,
    orders_router,
]
```

After restart, the endpoint is available at:

```text
GET /custom/orders
```

## What security is applied automatically

Every endpoint included in the FastAPI app receives the global protections controlled by `.env`:

- trusted host validation
- CORS policy
- request size limit
- security headers
- suspicious path blocking
- allowed HTTP method filtering
- optional HTTPS enforcement
- optional docs disabling
- optional admin IP allowlist for `/admin`
- global rate limiting

`create_secure_router` adds endpoint-level access control:

- requires a valid JWT
- rejects inactive users
- rejects stale tokens after password change/deactivation
- requires the configured permission
- can include additional dependencies such as rate limits

## Creating a custom permission

Custom permissions are simple strings. Use names that describe the resource and action:

```text
custom:orders:read
custom:orders:create
custom:orders:update
custom:orders:delete
```

Create and assign them through the admin API:

```bash
curl -X POST http://127.0.0.1:8000/admin/roles \
  -H "Authorization: Bearer <admin-token>" \
  -H "Content-Type: application/json" \
  -d '{"name":"orders_manager","permissions":["custom:orders:read","custom:orders:create"]}'
```

Then assign that role to a user or group.

## When to use generated CRUD vs custom endpoints

Use generated CRUD when the resource is simple and maps cleanly to fields in a JSON schema.

Use `app/custom/` when the endpoint needs:

- custom business rules
- external API calls
- multi-step database operations
- special permissions
- custom response shapes
- background jobs or service integrations

## Testing custom endpoints

After adding custom endpoints:

```bash
./scripts/restart.sh
./scripts/test_security.sh
./scripts/test_curl.sh
```

Add your own curl checks to `scripts/test_curl.sh` or create a project-specific script under `scripts/`.
