from fastapi import Depends

from app.core.permissions import create_secure_router
from app.core.rate_limit import default_rate_limit

router = create_secure_router(
    prefix="/custom/example",
    tags=["custom-example"],
    permission="generated:read",
    dependencies=[Depends(default_rate_limit)],
)


@router.get("")
def example_custom_endpoint():
    return {"message": "This custom endpoint is protected by default."}
