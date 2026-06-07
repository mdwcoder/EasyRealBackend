from collections.abc import Callable

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.users.models import User

bearer = HTTPBearer(auto_error=False)


def user_permission_names(user: User) -> set[str]:
    names: set[str] = set()
    for role in user.roles:
        names.update(permission.name for permission in role.permissions)
    for group in user.groups:
        for role in group.roles:
            names.update(permission.name for permission in role.permissions)
    if user.is_superuser:
        names.add("*")
    return names


def user_role_names(user: User) -> set[str]:
    names = {role.name for role in user.roles}
    for group in user.groups:
        names.update(role.name for role in group.roles)
    return names


def user_group_names(user: User) -> set[str]:
    return {group.name for group in user.groups}


def require_authentication(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_access_token(credentials.credentials)
    user = db.scalar(select(User).where(User.id == int(payload["sub"])))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive or missing user")
    if user.token_version != int(payload.get("tv", 0)):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token is no longer valid")
    return user


def require_permission(permission_name: str) -> Callable:
    def dependency(user: User = Depends(require_authentication)) -> User:
        permissions = user_permission_names(user)
        if "*" not in permissions and permission_name not in permissions:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return user

    return dependency


def require_role(role_name: str) -> Callable:
    def dependency(user: User = Depends(require_authentication)) -> User:
        if role_name not in user_role_names(user) and not user.is_superuser:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Role required")
        return user

    return dependency


def require_group(group_name: str) -> Callable:
    def dependency(user: User = Depends(require_authentication)) -> User:
        if group_name not in user_group_names(user) and not user.is_superuser:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Group required")
        return user

    return dependency


def require_superuser(user: User = Depends(require_authentication)) -> User:
    if not user.is_superuser and "superadmin" not in user_role_names(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Superuser required")
    return user


def create_secure_router(prefix: str, tags: list[str], permission: str, dependencies: list | None = None) -> APIRouter:
    deps = [Depends(require_permission(permission))]
    if dependencies:
        deps.extend(dependencies)
    return APIRouter(prefix=prefix, tags=tags, dependencies=deps)
