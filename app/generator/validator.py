import json
from pathlib import Path

from app.generator.schema_models import CrudSchema

RESERVED_NAMES = {"id", "created_at", "updated_at"}


def load_and_validate_schema(path: str | Path) -> CrudSchema:
    schema_path = Path(path)
    data = json.loads(schema_path.read_text(encoding="utf-8"))
    schema = CrudSchema.model_validate(data)
    entity_names: set[str] = set()
    for entity in schema.entities:
        if entity.name in entity_names:
            raise ValueError(f"Duplicate entity name: {entity.name}")
        entity_names.add(entity.name)
        field_names: set[str] = set()
        for field in entity.fields:
            if field.name in RESERVED_NAMES:
                raise ValueError(f"Field name is reserved: {field.name}")
            if field.name in field_names:
                raise ValueError(f"Duplicate field name in {entity.name}: {field.name}")
            field_names.add(field.name)
    return schema
