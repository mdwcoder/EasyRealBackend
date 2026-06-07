import time
from collections import defaultdict, deque

from app.core.config import get_settings

_failures: dict[str, deque[float]] = defaultdict(deque)
_locked_until: dict[str, float] = {}


def _key(email: str, client_ip: str) -> str:
    return f"{email.lower()}:{client_ip}"


def is_login_locked(email: str, client_ip: str) -> int:
    settings = get_settings()
    if not settings.login_lockout_enabled:
        return 0
    now = time.time()
    until = _locked_until.get(_key(email, client_ip), 0)
    if until <= now:
        _locked_until.pop(_key(email, client_ip), None)
        return 0
    return int(until - now)


def record_login_failure(email: str, client_ip: str) -> int:
    settings = get_settings()
    if not settings.login_lockout_enabled:
        return 0
    now = time.time()
    key = _key(email, client_ip)
    bucket = _failures[key]
    while bucket and bucket[0] <= now - settings.login_lockout_window_seconds:
        bucket.popleft()
    bucket.append(now)
    if len(bucket) >= settings.login_lockout_max_attempts:
        locked_until = now + settings.login_lockout_duration_seconds
        _locked_until[key] = locked_until
        bucket.clear()
        return settings.login_lockout_duration_seconds
    return 0


def clear_login_failures(email: str, client_ip: str) -> None:
    key = _key(email, client_ip)
    _failures.pop(key, None)
    _locked_until.pop(key, None)
