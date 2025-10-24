import json
from typing import Type
from pydantic import BaseModel, ValidationError

def validate_json(raw: str, model: Type[BaseModel]) -> BaseModel:
    data = json.loads(raw)
    return model.model_validate(data)

def try_models(raw: str, models: list[Type[BaseModel]]) -> BaseModel:
    last = None
    for m in models:
        try:
            return validate_json(raw, m)
        except ValidationError as e:
            last = e
    raise last or ValueError("No schema matched")
