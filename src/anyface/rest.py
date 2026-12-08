from __future__ import annotations

import traceback
from typing import Any

from anyface.output import to_jsonable
from anyface.security import is_local, is_trusted_host, trusted_hosts, warn_if_public
from anyface.spec import ConversionError, FunctionSpec

INSTALL_HINT = 'The REST API needs extra packages. Install them with: pip install "anyface-py[api]"'


def create_api(specs: list[FunctionSpec], title: str, bind_host: str = "127.0.0.1") -> Any:
    try:
        from fastapi import FastAPI, Request
        from fastapi.responses import JSONResponse, RedirectResponse
    except ImportError as error:
        raise SystemExit(INSTALL_HINT) from error

    api = FastAPI(title=title)
    allowed_hosts = trusted_hosts(bind_host)

    @api.middleware("http")
    async def reject_foreign_hosts(request: Request, call_next: Any) -> Any:
        if not is_trusted_host(request.headers.get("host"), allowed_hosts):
            return JSONResponse({"detail": "This server only answers requests addressed to localhost."}, 400)
        return await call_next(request)

    @api.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        return RedirectResponse("/docs")

    for spec in specs:
        add_route(api, spec, show_errors=is_local(bind_host))
    return api


def add_route(api: Any, spec: FunctionSpec, show_errors: bool) -> None:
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

        try:
            result = spec.call(values)
        except Exception as error:
            traceback.print_exc()
            # Error details can reveal file paths or data, so they are only sent to local callers.
            detail = f"{type(error).__name__}: {error}" if show_errors else "The function raised an error."
            raise HTTPException(status_code=500, detail=detail) from None
        return {"result": to_jsonable(result)}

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

    warn_if_public(host, "REST API")
    print(f"anyface: REST API running at http://{host}:{port}  (docs at /docs, Ctrl+C to stop)")
    uvicorn.run(create_api(specs, title, bind_host=host), host=host, port=port, log_level="warning")
