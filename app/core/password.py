import re

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    validate_password_strength(password)
    return password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return password_hasher.verify(hashed_password, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def validate_password_strength(password: str) -> None:
    settings = get_settings()
    if len(password) < settings.password_min_length:
        raise ValueError(f"Password must be at least {settings.password_min_length} characters long")
    checks = [
        (settings.password_require_lowercase, re.search(r"[a-z]", password), "lowercase"),
        (settings.password_require_uppercase, re.search(r"[A-Z]", password), "uppercase"),
        (settings.password_require_number, re.search(r"\d", password), "number"),
        (settings.password_require_symbol, re.search(r"[^A-Za-z0-9]", password), "symbol"),
    ]
    missing = [name for required, matched, name in checks if required and not matched]
    if missing:
        raise ValueError(f"Password must include: {', '.join(missing)}")
