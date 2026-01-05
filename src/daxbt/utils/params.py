from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict

from pydantic import BaseModel


def set_nested(model: BaseModel, path: str, value: Any) -> BaseModel:
    parts = path.split(".")
    data = model.model_dump()
    current = data
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value
    return model.__class__(**data)


def flatten_dict(config: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    result = {}
    for key, value in config.items():
        new_key = f"{prefix}{key}" if not prefix else f"{prefix}.{key}"
        if isinstance(value, dict):
            result.update(flatten_dict(value, new_key))
        else:
            result[new_key] = value
    return result
