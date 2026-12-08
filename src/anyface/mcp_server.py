from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable
from typing import Any

from anyface.output import to_jsonable
from anyface.spec import FunctionSpec

INSTALL_HINT = 'The MCP server needs extra packages. Install them with: pip install "anyface-py[mcp]"'


def create_mcp(specs: list[FunctionSpec], title: str) -> Any:
    server = server_class()(title)
    for spec in specs:
        server.add_tool(make_tool(spec), name=spec.name, description=spec.description or spec.name)
    return server


def server_class() -> Any:
    # The MCP SDK renamed FastMCP to MCPServer in version 2.
    try:
        from mcp.server.mcpserver import MCPServer

        return MCPServer
    except ImportError:
        pass
    try:
        from mcp.server.fastmcp import FastMCP

        return FastMCP
    except ImportError as error:
        raise SystemExit(INSTALL_HINT) from error


def make_tool(spec: FunctionSpec) -> Callable[..., Any]:
    from anyface.schema import convert_arguments, json_default, json_field

    async def tool(**arguments: Any) -> Any:
        values = convert_arguments(spec, arguments)
        # Runs in a thread so slow or async user functions never block the MCP event loop.
        result = await asyncio.to_thread(spec.call, values)
        return to_jsonable(result)

    parameters = []
    for param in spec.params:
        default = json_default(param)
        parameters.append(
            inspect.Parameter(
                param.name,
                inspect.Parameter.KEYWORD_ONLY,
                default=inspect.Parameter.empty if default is ... else default,
                annotation=json_field(param),
            )
        )

    tool.__name__ = spec.name
    tool.__signature__ = inspect.Signature(parameters)
    return tool


def serve_mcp(specs: list[FunctionSpec], title: str) -> None:
    # stdout carries the MCP protocol, so nothing else may be printed here.
    create_mcp(specs, title).run()
