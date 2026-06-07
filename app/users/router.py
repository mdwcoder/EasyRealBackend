from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.login_lockout import clear_login_failures, is_login_locked, record_login_failure
from app.core.password import verify_password
from app.core.permissions import require_authentication, require_permission
from app.core.rate_limit import login_rate_limit, register_rate_limit
from app.core.security import create_access_token
from app.db.session import get_db
from app.users.models import User
from app.users.schemas import (
    AdminUserUpdate,
    LoginRequest,
    PasswordChange,
    SelfDeleteRequest,
    Token,
    UserCreate,
    UserPublic,
    UserSelfUpdate,
)
from app.users.service import (
    assign_group,
    assign_role,
    authenticate_user,
    change_user_password,
    create_user,
    remove_group,
    remove_role,
    user_to_public,
)

auth_router = APIRouter(prefix="/auth", tags=["auth"])
user_router = APIRouter(prefix="/users", tags=["users"])
admin_router = APIRouter(
    prefix="/admin/users",
    tags=["admin-users"],
    dependencies=[Depends(require_permission("users:read"))],
)


@auth_router.post("/register", response_model=UserPublic, dependencies=[Depends(register_rate_limit)])
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if not get_settings().allow_registration:
        raise HTTPException(status_code=403, detail="Registration is disabled")
    user = create_user(db, payload)
    audit_log("user.register", user.id, f"user:{user.id}")
    return user_to_public(user)


@auth_router.post("/login", response_model=Token, dependencies=[Depends(login_rate_limit)])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    locked_seconds = is_login_locked(str(payload.email), client_ip)
    if locked_seconds:
        raise HTTPException(status_code=status.HTTP_423_LOCKED, detail=f"Login temporarily locked. Try again in {locked_seconds} seconds")
    user = authenticate_user(db, str(payload.email), payload.password)
    if not user:
        locked_for = record_login_failure(str(payload.email), client_ip)
        if locked_for:
            audit_log("user.login_locked", None, f"user-email:{payload.email}", f"locked_for={locked_for}")
            raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Login temporarily locked")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    clear_login_failures(str(payload.email), client_ip)
    audit_log("user.login", user.id, f"user:{user.id}")
    return {"access_token": create_access_token(user.id, user.email, user.token_version)}


@auth_router.get("/me", response_model=UserPublic)
def me(current_user: User = Depends(require_authentication)):
    return user_to_public(current_user)


@auth_router.post("/change-password")
def change_password(payload: PasswordChange, current_user: User = Depends(require_authentication), db: Session = Depends(get_db)):
    change_user_password(db, current_user, payload.current_password, payload.new_password)
    audit_log("user.change_password", current_user.id, f"user:{current_user.id}")
    return {"detail": "Password changed"}


@user_router.patch("/me", response_model=UserPublic)
def update_me(payload: UserSelfUpdate, current_user: User = Depends(require_authentication), db: Session = Depends(get_db)):
    if payload.email and payload.email.lower() != current_user.email:
        if not verify_password(payload.current_password or "", current_user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        current_user.email = str(payload.email).lower()
        current_user.token_version += 1
    for field in ("full_name", "username", "phone_number"):
        value = getattr(payload, field)
        if value is not None:
            setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    audit_log("user.update_self", current_user.id, f"user:{current_user.id}")
    return user_to_public(current_user)


@user_router.delete("/me")
def delete_me(payload: SelfDeleteRequest, current_user: User = Depends(require_authentication), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.is_active = False
    current_user.token_version += 1
    db.commit()
    audit_log("user.deactivate_self", current_user.id, f"user:{current_user.id}")
    return {"detail": "Account deactivated"}


@admin_router.get("", response_model=list[UserPublic])
def list_users(db: Session = Depends(get_db)):
    return [user_to_public(user) for user in db.scalars(select(User).order_by(User.id)).all()]


@admin_router.get("/{user_id}", response_model=UserPublic)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_to_public(user)


@admin_router.patch("/{user_id}", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def update_user(user_id: int, payload: AdminUserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, str(value).lower() if field == "email" else value)
    user.token_version += 1
    db.commit()
    db.refresh(user)
    audit_log("admin.user.update", None, f"user:{user.id}")
    return user_to_public(user)


@admin_router.delete("/{user_id}", dependencies=[Depends(require_permission("users:delete"))])
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    user.token_version += 1
    db.commit()
    audit_log("admin.user.deactivate", None, f"user:{user.id}")
    return {"detail": "User deactivated"}


@admin_router.post("/{user_id}/activate", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def activate_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = True
    user.token_version += 1
    db.commit()
    db.refresh(user)
    return user_to_public(user)


@admin_router.post("/{user_id}/deactivate", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def deactivate_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    user.token_version += 1
    db.commit()
    db.refresh(user)
    return user_to_public(user)


@admin_router.post("/{user_id}/roles/{role_name}", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def add_user_role(user_id: int, role_name: str, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_to_public(assign_role(db, user, role_name))


@admin_router.delete("/{user_id}/roles/{role_name}", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def delete_user_role(user_id: int, role_name: str, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_to_public(remove_role(db, user, role_name))


@admin_router.post("/{user_id}/groups/{group_name}", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def add_user_group(user_id: int, group_name: str, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_to_public(assign_group(db, user, group_name))


@admin_router.delete("/{user_id}/groups/{group_name}", response_model=UserPublic, dependencies=[Depends(require_permission("users:update"))])
def delete_user_group(user_id: int, group_name: str, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user_to_public(remove_group(db, user, group_name))
