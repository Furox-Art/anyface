import enum
from typing import Annotated, Any, Literal

from pydantic import Field

from anyface.spec import FunctionSpec, Param

JSON_TYPES = {"str": str, "int": int, "float": float, "bool": bool, "path": str}


def json_type(param: Param) -> Any:
    if param.kind == "choice":
        values = tuple(choice.name if isinstance(choice, enum.Enum) else choice for choice in param.choices)
        base = Literal[values]
    elif param.kind == "list":
        base = list[JSON_TYPES[param.item_kind]]
    else:
        base = JSON_TYPES[param.kind]
    return base | None if param.optional else base


def json_default(param: Param) -> Any:
    if param.required:
        return ...
    if isinstance(param.default, enum.Enum):
        return param.default.name
    if param.kind == "path" and param.default is not None:
        return str(param.default)
    return param.default


def json_field(param: Param) -> Any:
    return Annotated[json_type(param), Field(description=param.help or None)]


def convert_arguments(spec: FunctionSpec, arguments: dict[str, Any]) -> dict[str, Any]:
    values = {}
    for param in spec.params:
        if param.name not in arguments:
            continue
        value = arguments[param.name]
        values[param.name] = None if value is None else param.convert(value)
    return values
