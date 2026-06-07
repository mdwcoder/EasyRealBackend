import argparse

from app.db.init_db import init_database
from app.db.session import SessionLocal
from app.generator.codegen import apply_generated_permissions, generate_files
from app.generator.validator import load_and_validate_schema


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CRUD files from a JSON schema.")
    parser.add_argument("schema_path")
    args = parser.parse_args()
    schema = load_and_validate_schema(args.schema_path)
    generate_files(schema)
    init_database()
    with SessionLocal() as db:
        apply_generated_permissions(db, schema)
    print(f"Generated CRUD for {len(schema.entities)} entity/entities.")


if __name__ == "__main__":
    main()
