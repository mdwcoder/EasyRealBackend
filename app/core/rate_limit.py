import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status

from app.core.config import get_settings

_buckets: dict[str, deque[float]] = defaultdict(deque)


def _parse_limit(limit: str) -> tuple[int, int]:
    count, period = limit.split("/", 1)
    seconds = {"second": 1, "minute": 60, "hour": 3600}.get(period.rstrip("s"), 60)
    return int(count), seconds


def rate_limiter(limit_getter: Callable[[], str]):
    async def dependency(request: Request):
        limit = limit_getter()
        count, seconds = _parse_limit(limit)
        client = request.client.host if request.client else "unknown"
        key = f"{client}:{request.url.path}:{limit}"
        now = time.time()
        bucket = _buckets[key]
        while bucket and bucket[0] <= now - seconds:
            bucket.popleft()
        if len(bucket) >= count:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
        bucket.append(now)

    return dependency


default_rate_limit = rate_limiter(lambda: get_settings().rate_limit_general)
login_rate_limit = rate_limiter(lambda: get_settings().rate_limit_login)
register_rate_limit = rate_limiter(lambda: get_settings().rate_limit_register)
admin_rate_limit = rate_limiter(lambda: get_settings().rate_limit_admin)


def rate_limit_dependency():
    return Depends(default_rate_limit)
