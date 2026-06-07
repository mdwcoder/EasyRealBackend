from typing import Literal

from pydantic import BaseModel, Field

FieldType = Literal["str", "int", "float", "bool", "datetime", "text"]


class FieldDefinition(BaseModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    type: FieldType
    required: bool = False
    default: str | int | float | bool | None = None
    max_length: int | None = Field(default=None, gt=0, le=5000)


class EntityDefinition(BaseModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    display_name: str
    permissions: dict[Literal["create", "read", "update", "delete"], list[str]]
    fields: list[FieldDefinition] = Field(min_length=1)


class CrudSchema(BaseModel):
    entities: list[EntityDefinition] = Field(min_length=1)
