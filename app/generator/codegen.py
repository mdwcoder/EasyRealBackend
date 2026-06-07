from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.access.service import get_or_create_permission
from app.generator.schema_models import CrudSchema, EntityDefinition, FieldDefinition

GENERATED_DIR = Path("app/generated")


def _column_type(field: FieldDefinition) -> str:
    if field.type in {"str", "text"}:
        length = field.max_length or (5000 if field.type == "text" else 255)
        return f"String({length})"
    if field.type == "int":
        return "Integer"
    if field.type == "float":
        return "Float"
    if field.type == "bool":
        return "Boolean"
    if field.type == "datetime":
        return "DateTime(timezone=True)"
    raise ValueError(f"Unsupported type: {field.type}")


def _python_type(field: FieldDefinition) -> str:
    mapping = {"str": "str", "text": "str", "int": "int", "float": "float", "bool": "bool", "datetime": "datetime"}
    base = mapping[field.type]
    return base if field.required else f"{base} | None"


def _default_expression(field: FieldDefinition) -> str:
    if field.default is None:
        return "default=None" if not field.required else ""
    return f"default={field.default!r}"


def _class_name(name: str) -> str:
    return "".join(part.capitalize() for part in name.split("_"))


def generate_files(schema: CrudSchema) -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    (GENERATED_DIR / "__init__.py").write_text('"""Generated CRUD package."""\n', encoding="utf-8")
    (GENERATED_DIR / "README.md").write_text("Generated CRUD files live here. Regenerate from trusted JSON schemas only.\n", encoding="utf-8")
    _write_models(schema)
    _write_schemas(schema)
    _write_service(schema)
    _write_router(schema)


def _write_models(schema: CrudSchema) -> None:
    lines = [
        "from datetime import datetime, timezone",
        "",
        "from sqlalchemy import Boolean, DateTime, Float, Integer, String",
        "from sqlalchemy.orm import Mapped, mapped_column",
        "",
        "from app.db.base import Base",
        "",
    ]
    for entity in schema.entities:
        cls = _class_name(entity.name)
        lines += [
            f"class {cls}(Base):",
            f'    __tablename__ = "{entity.name}"',
            "",
            "    id: Mapped[int] = mapped_column(primary_key=True)",
        ]
        for field in entity.fields:
            nullable = "False" if field.required else "True"
            default = _default_expression(field)
            args = f"{_column_type(field)}, nullable={nullable}"
            if default:
                args = f"{args}, {default}"
            lines.append(f"    {field.name}: Mapped[{_python_type(field)}] = mapped_column({args})")
        lines += [
            "    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))",
            "    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))",
            "",
        ]
    (GENERATED_DIR / "models.py").write_text("\n".join(lines), encoding="utf-8")


def _write_schemas(schema: CrudSchema) -> None:
    lines = ["from datetime import datetime", "", "from pydantic import BaseModel, ConfigDict, Field", ""]
    for entity in schema.entities:
        cls = _class_name(entity.name)
        for suffix in ("Create", "Update", "Public"):
            lines.append(f"class {cls}{suffix}(BaseModel):")
            if suffix == "Public":
                lines.append("    model_config = ConfigDict(from_attributes=True)")
            if suffix == "Public":
                lines.append("    id: int")
            for field in entity.fields:
                typ = _python_type(field if suffix == "Create" else FieldDefinition(name=field.name, type=field.type, required=False, max_length=field.max_length))
                default = "" if suffix == "Create" and field.required else " = None"
                extra = f", max_length={field.max_length}" if field.max_length and field.type in {"str", "text"} else ""
                if field.type in {"str", "text"} and (field.required and suffix == "Create"):
                    lines.append(f"    {field.name}: {typ} = Field(...{extra})")
                elif field.type in {"str", "text"} and suffix != "Public":
                    lines.append(f"    {field.name}: {typ} = Field(default=None{extra})")
                else:
                    lines.append(f"    {field.name}: {typ}{default}")
            if suffix == "Public":
                lines += ["    created_at: datetime", "    updated_at: datetime"]
            lines.append("")
    (GENERATED_DIR / "schemas.py").write_text("\n".join(lines), encoding="utf-8")


def _write_service(schema: CrudSchema) -> None:
    lines = [
        "from fastapi import HTTPException",
        "from sqlalchemy import select",
        "from sqlalchemy.orm import Session",
        "",
        "from app.generated import models",
        "",
        "",
        "def list_items(db: Session, model):",
        "    return db.scalars(select(model).order_by(model.id)).all()",
        "",
        "",
        "def get_item(db: Session, model, item_id: int):",
        "    item = db.get(model, item_id)",
        "    if not item:",
        "        raise HTTPException(status_code=404, detail='Item not found')",
        "    return item",
        "",
        "",
        "def create_item(db: Session, model, payload):",
        "    item = model(**payload.model_dump())",
        "    db.add(item)",
        "    db.commit()",
        "    db.refresh(item)",
        "    return item",
        "",
        "",
        "def update_item(db: Session, model, item_id: int, payload):",
        "    item = get_item(db, model, item_id)",
        "    for field, value in payload.model_dump(exclude_unset=True).items():",
        "        setattr(item, field, value)",
        "    db.commit()",
        "    db.refresh(item)",
        "    return item",
        "",
        "",
        "def delete_item(db: Session, model, item_id: int):",
        "    item = get_item(db, model, item_id)",
        "    db.delete(item)",
        "    db.commit()",
        "    return {'detail': 'Item deleted'}",
        "",
    ]
    (GENERATED_DIR / "service.py").write_text("\n".join(lines), encoding="utf-8")


def _write_router(schema: CrudSchema) -> None:
    lines = [
        "from fastapi import APIRouter, Depends",
        "from sqlalchemy.orm import Session",
        "",
        "from app.core.permissions import require_permission",
        "from app.core.rate_limit import default_rate_limit",
        "from app.db.session import get_db",
        "from app.generated import models, schemas, service",
        "",
        "router = APIRouter(prefix='/generated', tags=['generated'], dependencies=[Depends(default_rate_limit)])",
        "",
    ]
    for entity in schema.entities:
        cls = _class_name(entity.name)
        name = entity.name
        lines += [
            f"@router.post('/{name}', response_model=schemas.{cls}Public, dependencies=[Depends(require_permission('generated:{name}:create'))])",
            f"def create_{name}(payload: schemas.{cls}Create, db: Session = Depends(get_db)):",
            f"    return service.create_item(db, models.{cls}, payload)",
            "",
            f"@router.get('/{name}', response_model=list[schemas.{cls}Public], dependencies=[Depends(require_permission('generated:{name}:read'))])",
            f"def list_{name}(db: Session = Depends(get_db)):",
            f"    return service.list_items(db, models.{cls})",
            "",
            f"@router.get('/{name}/{{item_id}}', response_model=schemas.{cls}Public, dependencies=[Depends(require_permission('generated:{name}:read'))])",
            f"def get_{name}(item_id: int, db: Session = Depends(get_db)):",
            f"    return service.get_item(db, models.{cls}, item_id)",
            "",
            f"@router.patch('/{name}/{{item_id}}', response_model=schemas.{cls}Public, dependencies=[Depends(require_permission('generated:{name}:update'))])",
            f"def update_{name}(item_id: int, payload: schemas.{cls}Update, db: Session = Depends(get_db)):",
            f"    return service.update_item(db, models.{cls}, item_id, payload)",
            "",
            f"@router.delete('/{name}/{{item_id}}', dependencies=[Depends(require_permission('generated:{name}:delete'))])",
            f"def delete_{name}(item_id: int, db: Session = Depends(get_db)):",
            f"    return service.delete_item(db, models.{cls}, item_id)",
            "",
        ]
    (GENERATED_DIR / "router.py").write_text("\n".join(lines), encoding="utf-8")


def apply_generated_permissions(db: Session, schema: CrudSchema) -> None:
    from app.access.models import Role

    for entity in schema.entities:
        for action, role_names in entity.permissions.items():
            permission = get_or_create_permission(db, f"generated:{entity.name}:{action}")
            for role_name in role_names:
                role = db.scalar(select(Role).where(Role.name == role_name))
                if role and permission not in role.permissions:
                    role.permissions.append(permission)
    db.commit()
