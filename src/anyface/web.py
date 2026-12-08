from __future__ import annotations

import email.policy
import mimetypes
import secrets
import tempfile
import traceback
from dataclasses import dataclass
from email.parser import BytesParser
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from string import Template
from typing import Any
from urllib.parse import parse_qs, quote, unquote

from anyface.output import to_text
from anyface.spec import ConversionError, FunctionSpec, Param, choice_label

PAGE = Template(resources.files("anyface").joinpath("templates/page.html").read_text(encoding="utf-8"))
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp"}

Fields = dict[str, list[str]]
Files = dict[str, tuple[str, bytes]]


@dataclass
class Response:
    status: int
    body: bytes
    content_type: str = "text/html; charset=utf-8"
    headers: tuple[tuple[str, str], ...] = ()


class WebApp:
    def __init__(self, specs: list[FunctionSpec], title: str) -> None:
        self.specs = {spec.name: spec for spec in specs}
        self.title = title
        self.downloads: dict[str, Path] = {}
        self.upload_dir = Path(tempfile.mkdtemp(prefix="anyface-"))

    def handle_get(self, path: str) -> Response:
        path = unquote(path.split("?")[0])
        if path == "/":
            if len(self.specs) == 1:
                return self.form_page(next(iter(self.specs.values())))
            return self.index_page()
        if path.startswith("/run/") and path[5:] in self.specs:
            return self.form_page(self.specs[path[5:]])
        if path.startswith("/download/"):
            return self.download(path[10:])
        return self.not_found()

    def handle_post(self, path: str, content_type: str, body: bytes) -> Response:
        path = unquote(path.split("?")[0])
        spec = self.specs.get(path.removeprefix("/run/")) if path.startswith("/run/") else None
        if spec is None:
            return self.not_found()

        fields, files = parse_form(content_type, body)
        values, errors = self.collect_values(spec, fields, files)
        if errors:
            return self.form_page(spec, fields, errors=errors)

        try:
            result = spec.call(values)
        except Exception as error:
            traceback.print_exc()
            message = f"{type(error).__name__}: {error}"
            return self.form_page(spec, fields, result_html=error_box(message))
        return self.form_page(spec, fields, result_html=self.result_box(result))

    def collect_values(self, spec: FunctionSpec, fields: Fields, files: Files) -> tuple[dict[str, Any], dict[str, str]]:
        values: dict[str, Any] = {}
        errors: dict[str, str] = {}

        for param in spec.params:
            if param.kind == "bool":
                values[param.name] = param.name in fields
                continue

            raw = self.raw_value(param, fields, files)
            if raw is None:
                if param.required:
                    errors[param.name] = "This field is required."
                continue

            try:
                values[param.name] = param.convert(raw)
            except ConversionError as error:
                errors[param.name] = str(error)

        return values, errors

    def raw_value(self, param: Param, fields: Fields, files: Files) -> Any:
        if param.kind == "path":
            upload = files.get(param.name)
            return self.save_upload(*upload) if upload else None

        text = first(fields, param.name)
        if param.kind == "list":
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            return lines or None
        return text.strip() or None

    def save_upload(self, filename: str, content: bytes) -> Path:
        folder = self.upload_dir / secrets.token_hex(4)
        folder.mkdir()
        target = folder / (Path(filename).name or "upload")
        target.write_bytes(content)
        return target

    def result_box(self, result: Any) -> str:
        parts = []
        if isinstance(result, Path) and result.is_file():
            token = secrets.token_urlsafe(8)
            self.downloads[token] = result
            link = f"/download/{token}"
            if result.suffix.lower() in IMAGE_SUFFIXES:
                parts.append(f'<img src="{link}" alt="{escape(result.name)}">')
            parts.append(f'<a href="{link}" download="{escape(result.name)}">Download {escape(result.name)}</a>')
        else:
            text = to_text(result)
            parts.append(f"<pre>{escape(text)}</pre>" if text is not None else "<p>Done.</p>")
        return f'<section class="card result"><h2>Result</h2>{"".join(parts)}</section>'

    def form_page(
        self,
        spec: FunctionSpec,
        fields: Fields | None = None,
        errors: dict[str, str] | None = None,
        result_html: str = "",
    ) -> Response:
        fields = fields or {}
        errors = errors or {}
        back = '<header><a href="/">&larr; All functions</a></header>' if len(self.specs) > 1 else ""
        description = f'<p class="description">{escape(spec.description)}</p>' if spec.description else ""
        inputs = "".join(render_field(param, fields, errors.get(param.name)) for param in spec.params)
        body = (
            f"{back}<h1>{escape(title_case(spec.name))}</h1>{description}"
            f'<form class="card" method="post" action="/run/{quote(spec.name)}" enctype="multipart/form-data">'
            f'{inputs}<button type="submit">Run</button></form>{result_html}'
        )
        return page(title_case(spec.name), body)

    def index_page(self) -> Response:
        links = "".join(
            f'<a href="/run/{quote(spec.name)}">{escape(title_case(spec.name))}<span>{escape(spec.summary)}</span></a>'
            for spec in self.specs.values()
        )
        body = f'<h1>{escape(self.title)}</h1><nav class="card functions">{links}</nav>'
        return page(self.title, body)

    def download(self, token: str) -> Response:
        file = self.downloads.get(token)
        if file is None or not file.is_file():
            return self.not_found()
        content_type = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        disposition = f"inline; filename*=UTF-8''{quote(file.name)}"
        return Response(200, file.read_bytes(), content_type, (("Content-Disposition", disposition),))

    def not_found(self) -> Response:
        body = '<h1>Not found</h1><p><a href="/">Back to the start</a></p>'
        return page("Not found", body, status=404)


def render_field(param: Param, fields: Fields, error: str | None) -> str:
    label = escape(title_case(param.name))
    marker = ' <span class="required">*</span>' if param.required and param.kind != "bool" else ""
    help_html = f'<p class="help">{escape(param.help)}</p>' if param.help else ""
    error_html = f'<p class="field-error">{escape(error)}</p>' if error else ""
    name = escape(param.name)

    if param.kind == "bool":
        checked = param.name in fields if fields else param.default is True
        control = f'<input type="checkbox" id="{name}" name="{name}"{" checked" if checked else ""}>'
        return f'<div class="field checkbox"><label for="{name}">{control} {label}</label>{help_html}{error_html}</div>'

    control = render_control(param, current_text(param, fields))
    return f'<div class="field"><label for="{name}">{label}{marker}</label>{help_html}{control}{error_html}</div>'


def render_control(param: Param, text: str) -> str:
    name = escape(param.name)
    required = " required" if param.required else ""

    if param.kind == "path":
        return f'<input type="file" id="{name}" name="{name}"{required}>'
    if param.kind == "choice":
        options = "".join(
            f'<option{" selected" if label == text else ""}>{escape(label)}</option>' for label in param.choice_labels
        )
        return f'<select id="{name}" name="{name}">{options}</select>'
    if param.kind == "list":
        return f'<textarea id="{name}" name="{name}" placeholder="One item per line"{required}>{escape(text)}</textarea>'
    if param.kind in ("int", "float"):
        step = "1" if param.kind == "int" else "any"
        return f'<input type="number" step="{step}" id="{name}" name="{name}" value="{escape(text)}"{required}>'
    return f'<input type="text" id="{name}" name="{name}" value="{escape(text)}"{required}>'


def current_text(param: Param, fields: Fields) -> str:
    if param.name in fields:
        return first(fields, param.name)
    if param.required or param.default is None:
        return ""
    if param.kind == "list":
        return "\n".join(map(str, param.default))
    return choice_label(param.default)


def error_box(message: str) -> str:
    return f'<section class="card result error"><h2>Error</h2><pre>{escape(message)}</pre></section>'


def page(title: str, body: str, status: int = 200) -> Response:
    html = PAGE.safe_substitute(title=escape(title), body=body)
    return Response(status, html.encode("utf-8"))


def title_case(name: str) -> str:
    return name.replace("_", " ").strip().capitalize()


def first(fields: Fields, name: str) -> str:
    values = fields.get(name) or [""]
    return values[0]


def parse_form(content_type: str, body: bytes) -> tuple[Fields, Files]:
    if content_type.startswith("application/x-www-form-urlencoded"):
        return parse_qs(body.decode("utf-8"), keep_blank_values=True), {}
    if not content_type.startswith("multipart/form-data"):
        return {}, {}

    header = f"Content-Type: {content_type}\r\n\r\n".encode("utf-8")
    message = BytesParser(policy=email.policy.HTTP).parsebytes(header + body)
    fields: Fields = {}
    files: Files = {}

    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        content = part.get_payload(decode=True) or b""
        if filename is None:
            fields.setdefault(name, []).append(content.decode("utf-8"))
        elif filename:
            files[name] = (filename, content)
    return fields, files


def make_handler(app: WebApp) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send(app.handle_get(self.path))

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length)
            self.send(app.handle_post(self.path, self.headers.get("Content-Type", ""), body))

        def send(self, response: Response) -> None:
            self.send_response(response.status)
            self.send_header("Content-Type", response.content_type)
            self.send_header("Content-Length", str(len(response.body)))
            for key, value in response.headers:
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(response.body)

    return Handler


def serve_web(specs: list[FunctionSpec], title: str, host: str, port: int) -> None:
    try:
        server = ThreadingHTTPServer((host, port), make_handler(WebApp(specs, title)))
    except OSError as error:
        raise SystemExit(f"anyface: can't use port {port} ({error.strerror}). Pick another one with --port.") from None
    print(f"anyface: web form running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
