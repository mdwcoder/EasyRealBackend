from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access.models import Group, Permission, Role
from app.access.schemas import GroupCreate, GroupPublic, GroupUpdate, PermissionPublic, RoleCreate, RolePublic, RoleUpdate
from app.access.service import get_or_create_permission, serialize_group, serialize_role
from app.core.permissions import require_permission
from app.core.rate_limit import admin_rate_limit
from app.db.session import get_db

router = APIRouter(prefix="/admin", tags=["access"], dependencies=[Depends(admin_rate_limit), Depends(require_permission("admin:access"))])


@router.get("/permissions", response_model=list[PermissionPublic], dependencies=[Depends(require_permission("roles:read"))])
def list_permissions(db: Session = Depends(get_db)):
    return [{"name": p.name, "description": p.description} for p in db.scalars(select(Permission).order_by(Permission.name)).all()]


@router.get("/roles", response_model=list[RolePublic], dependencies=[Depends(require_permission("roles:read"))])
def list_roles(db: Session = Depends(get_db)):
    return [serialize_role(role) for role in db.scalars(select(Role).order_by(Role.name)).all()]


@router.post("/roles", response_model=RolePublic, dependencies=[Depends(require_permission("roles:create"))])
def create_role(payload: RoleCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Role).where(Role.name == payload.name)):
        raise HTTPException(status_code=409, detail="Role already exists")
    role = Role(name=payload.name, description=payload.description)
    role.permissions = [get_or_create_permission(db, name) for name in payload.permissions]
    db.add(role)
    db.commit()
    db.refresh(role)
    return serialize_role(role)


@router.patch("/roles/{role_name}", response_model=RolePublic, dependencies=[Depends(require_permission("roles:update"))])
def update_role(role_name: str, payload: RoleUpdate, db: Session = Depends(get_db)):
    role = db.scalar(select(Role).where(Role.name == role_name))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if payload.description is not None:
        role.description = payload.description
    if payload.permissions is not None:
        role.permissions = [get_or_create_permission(db, name) for name in payload.permissions]
    db.commit()
    db.refresh(role)
    return serialize_role(role)


@router.delete("/roles/{role_name}", dependencies=[Depends(require_permission("roles:delete"))])
def delete_role(role_name: str, db: Session = Depends(get_db)):
    role = db.scalar(select(Role).where(Role.name == role_name))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.is_system:
        raise HTTPException(status_code=400, detail="System roles cannot be deleted")
    db.delete(role)
    db.commit()
    return {"detail": "Role deleted"}


@router.get("/groups", response_model=list[GroupPublic], dependencies=[Depends(require_permission("groups:read"))])
def list_groups(db: Session = Depends(get_db)):
    return [serialize_group(group) for group in db.scalars(select(Group).order_by(Group.name)).all()]


@router.post("/groups", response_model=GroupPublic, dependencies=[Depends(require_permission("groups:create"))])
def create_group(payload: GroupCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Group).where(Group.name == payload.name)):
        raise HTTPException(status_code=409, detail="Group already exists")
    roles = db.scalars(select(Role).where(Role.name.in_(payload.roles))).all() if payload.roles else []
    group = Group(name=payload.name, description=payload.description, roles=roles)
    db.add(group)
    db.commit()
    db.refresh(group)
    return serialize_group(group)


@router.patch("/groups/{group_name}", response_model=GroupPublic, dependencies=[Depends(require_permission("groups:update"))])
def update_group(group_name: str, payload: GroupUpdate, db: Session = Depends(get_db)):
    group = db.scalar(select(Group).where(Group.name == group_name))
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if payload.description is not None:
        group.description = payload.description
    if payload.roles is not None:
        group.roles = db.scalars(select(Role).where(Role.name.in_(payload.roles))).all()
    db.commit()
    db.refresh(group)
    return serialize_group(group)


@router.delete("/groups/{group_name}", dependencies=[Depends(require_permission("groups:delete"))])
def delete_group(group_name: str, db: Session = Depends(get_db)):
    group = db.scalar(select(Group).where(Group.name == group_name))
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group.is_system:
        raise HTTPException(status_code=400, detail="System groups cannot be deleted")
    db.delete(group)
    db.commit()
    return {"detail": "Group deleted"}
