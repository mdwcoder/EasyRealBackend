from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, model_validator


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserPublic(BaseModel):
    id: int
    email: EmailStr
    full_name: str | None = None
    username: str | None = None
    phone_number: str | None = None
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None = None
    roles: list[str] = []
    groups: list[str] = []


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12)
    full_name: str | None = Field(default=None, max_length=120)
    username: str | None = Field(default=None, max_length=80)
    phone_number: str | None = Field(default=None, max_length=40)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserSelfUpdate(BaseModel):
    email: EmailStr | None = None
    current_password: str | None = None
    full_name: str | None = Field(default=None, max_length=120)
    username: str | None = Field(default=None, max_length=80)
    phone_number: str | None = Field(default=None, max_length=40)

    @model_validator(mode="after")
    def require_password_for_email(self):
        if self.email and not self.current_password:
            raise ValueError("current_password is required when changing email")
        return self


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12)


class SelfDeleteRequest(BaseModel):
    current_password: str


class AdminUserUpdate(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=120)
    username: str | None = Field(default=None, max_length=80)
    phone_number: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None
    is_superuser: bool | None = None
