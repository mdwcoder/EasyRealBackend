# Custom endpoints

Put project-specific routers in this package. Use `create_secure_router` so authentication, permission checks, and optional rate limiting are explicit at router creation time.

Global security measures controlled by `.env` apply automatically to these routers after they are registered:

- trusted hosts
- CORS
- security headers
- request size limit
- suspicious path blocking
- allowed HTTP methods
- optional HTTPS enforcement
- global rate limiting

```python
from fastapi import Depends
from app.core.permissions import create_secure_router
from app.core.rate_limit import default_rate_limit

router = create_secure_router(
    prefix="/custom/example",
    tags=["custom-example"],
    permission="custom:example:read",
    dependencies=[Depends(default_rate_limit)],
)
```

Register your router in `app/custom/routers.py`:

```python
from app.custom.example_router import router as example_router
from app.custom.orders_router import router as orders_router

custom_routers = [
    example_router,
    orders_router,
]
```

See `docs/DEVELOPER_CUSTOMIZATION.md` for the full workflow.
