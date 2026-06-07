from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

class ProductsCreate(BaseModel):
    name: str = Field(..., max_length=120)
    price: float
    stock: int | None = None
    description: str | None = Field(default=None, max_length=500)

class ProductsUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    price: float | None = None
    stock: int | None = None
    description: str | None = Field(default=None, max_length=500)

class ProductsPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str | None = None
    price: float | None = None
    stock: int | None = None
    description: str | None = None
    created_at: datetime
    updated_at: datetime
