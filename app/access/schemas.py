from pydantic import BaseModel, Field


class PermissionPublic(BaseModel):
    name: str
    description: str | None = None


class RoleCreate(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9:_-]{2,80}$")
    description: str | None = None
    permissions: list[str] = []


class RoleUpdate(BaseModel):
    description: str | None = None
    permissions: list[str] | None = None


class RolePublic(BaseModel):
    name: str
    description: str | None = None
    permissions: list[str] = []


class GroupCreate(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9:_-]{2,80}$")
    description: str | None = None
    roles: list[str] = []


class GroupUpdate(BaseModel):
    description: str | None = None
    roles: list[str] | None = None


class GroupPublic(BaseModel):
    name: str
    description: str | None = None
    roles: list[str] = []
