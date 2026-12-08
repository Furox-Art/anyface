from __future__ import annotations

from typing import Any

from anyface.output import to_jsonable
from anyface.spec import ConversionError, FunctionSpec

INSTALL_HINT = 'The REST API needs extra packages. Install them with: pip install "anyface[api]"'


def create_api(specs: list[FunctionSpec], title: str) -> Any:
    try:
        from fastapi import FastAPI
        from fastapi.responses import RedirectResponse
    except ImportError as error:
        raise SystemExit(INSTALL_HINT) from error

    api = FastAPI(title=title)

    @api.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        return RedirectResponse("/docs")

    for spec in specs:
        add_route(api, spec)
    return api


def add_route(api: Any, spec: FunctionSpec) -> None:
    from fastapi import Body, HTTPException
    from pydantic import create_model

    from anyface.schema import convert_arguments, json_default, json_field

    fields = {param.name: (json_field(param), json_default(param)) for param in spec.params}
    model = create_model(f"{spec.name}_input", **fields)

    def endpoint(payload: Any = Body(...)) -> dict[str, Any]:
        try:
            values = convert_arguments(spec, payload.model_dump())
        except ConversionError as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        return {"result": to_jsonable(spec.call(values))}

    # The body model is built at runtime, so it is attached after the function is defined.
    endpoint.__annotations__["payload"] = model
    api.post(f"/{spec.name}", name=spec.name, summary=spec.summary or None, description=spec.description or None)(
        endpoint
    )


def serve_api(specs: list[FunctionSpec], title: str, host: str, port: int) -> None:
    try:
        import uvicorn
    except ImportError as error:
        raise SystemExit(INSTALL_HINT) from error

    print(f"anyface: REST API running at http://{host}:{port}  (docs at /docs, Ctrl+C to stop)")
    uvicorn.run(create_api(specs, title), host=host, port=port, log_level="warning")
