# Generated CRUD

Schemas are JSON files with an `entities` array. Each entity has a safe lowercase name, display name, action-to-role permissions, and fields.

Supported field types are `str`, `int`, `float`, `bool`, `datetime`, and `text`. Field names must be lowercase identifiers and cannot be `id`, `created_at`, or `updated_at`.

Example:

```bash
.venv/bin/python -m app.generator.cli schemas/example.schema.json
```

Generated files:

- `app/generated/models.py`
- `app/generated/schemas.py`
- `app/generated/service.py`
- `app/generated/router.py`

Routes:

- `POST /generated/products`
- `GET /generated/products`
- `GET /generated/products/{id}`
- `PATCH /generated/products/{id}`
- `DELETE /generated/products/{id}`

The generator never uses `eval`, `exec`, arbitrary imports, or arbitrary SQL. Review generated files before committing project-specific customizations.
