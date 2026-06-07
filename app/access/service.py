from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access.defaults import DEFAULT_GROUPS, DEFAULT_PERMISSIONS, DEFAULT_ROLES
from app.access.models import Group, Permission, Role


def get_or_create_permission(db: Session, name: str, description: str | None = None) -> Permission:
    permission = db.scalar(select(Permission).where(Permission.name == name))
    if permission:
        return permission
    permission = Permission(name=name, description=description)
    db.add(permission)
    db.flush()
    return permission


def get_or_create_role(db: Session, name: str, description: str | None = None, is_system: bool = False) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role:
        return role
    role = Role(name=name, description=description, is_system=is_system)
    db.add(role)
    db.flush()
    return role


def get_or_create_group(db: Session, name: str, description: str | None = None, is_system: bool = False) -> Group:
    group = db.scalar(select(Group).where(Group.name == name))
    if group:
        return group
    group = Group(name=name, description=description, is_system=is_system)
    db.add(group)
    db.flush()
    return group


def create_default_access_control(db: Session) -> None:
    for permission_name in DEFAULT_PERMISSIONS:
        get_or_create_permission(db, permission_name)
    for role_name, permission_names in DEFAULT_ROLES.items():
        role = get_or_create_role(db, role_name, is_system=True)
        role.permissions = [get_or_create_permission(db, name) for name in permission_names]
    for group_name, role_names in DEFAULT_GROUPS.items():
        group = get_or_create_group(db, group_name, is_system=True)
        group.roles = [get_or_create_role(db, name) for name in role_names]
    db.commit()


def serialize_role(role: Role) -> dict:
    return {"name": role.name, "description": role.description, "permissions": [p.name for p in role.permissions]}


def serialize_group(group: Group) -> dict:
    return {"name": group.name, "description": group.description, "roles": [r.name for r in group.roles]}
