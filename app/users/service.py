from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access.models import Group, Role
from app.access.service import get_or_create_group, get_or_create_role
from app.core.password import hash_password, validate_password_strength, verify_password
from app.users.models import User
from app.users.schemas import UserCreate


def user_to_public(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "username": user.username,
        "phone_number": user.phone_number,
        "is_active": user.is_active,
        "is_superuser": user.is_superuser,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "last_login_at": user.last_login_at,
        "roles": [role.name for role in user.roles],
        "groups": [group.name for group in user.groups],
    }


def create_user(db: Session, payload: UserCreate, is_superuser: bool = False) -> User:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    if payload.username and db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already registered")
    user = User(
        email=str(payload.email).lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        username=payload.username,
        phone_number=payload.phone_number,
        is_superuser=is_superuser,
    )
    user.roles.append(get_or_create_role(db, "superadmin" if is_superuser else "user"))
    user.groups.append(get_or_create_group(db, "administrators" if is_superuser else "users"))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def change_user_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    validate_password_strength(new_password)
    user.hashed_password = hash_password(new_password)
    user.token_version += 1
    db.commit()


def assign_role(db: Session, user: User, role_name: str) -> User:
    role = db.scalar(select(Role).where(Role.name == role_name))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role not in user.roles:
        user.roles.append(role)
    db.commit()
    db.refresh(user)
    return user


def remove_role(db: Session, user: User, role_name: str) -> User:
    user.roles = [role for role in user.roles if role.name != role_name]
    db.commit()
    db.refresh(user)
    return user


def assign_group(db: Session, user: User, group_name: str) -> User:
    group = db.scalar(select(Group).where(Group.name == group_name))
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group not in user.groups:
        user.groups.append(group)
    db.commit()
    db.refresh(user)
    return user


def remove_group(db: Session, user: User, group_name: str) -> User:
    user.groups = [group for group in user.groups if group.name != group_name]
    db.commit()
    db.refresh(user)
    return user
