"""Inspect Tool model fields."""

from mcp import types

# Tool is a pydantic model - check its fields
for f_name, f_info in types.Tool.model_fields.items():
    print(
        f"{f_name}: {f_info.annotation} {'(required)' if f_info.is_required() else f'default={f_info.default}'}"
    )
