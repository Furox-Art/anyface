import asyncio
from enum import Enum
from pathlib import Path
from typing import Annotated, Literal

import pytest

from anyface import App
from anyface.web import WebApp


class Case(Enum):
    upper = "upper"
    lower = "lower"


def make_app() -> App:
    app = App(title="Tools")

    @app
    def shout(
        text: Annotated[str, "What to say."],
        times: int = 1,
        exclaim: bool = False,
        case: Case = Case.upper,
    ) -> str:
        said = " ".join([getattr(text, case.value)()] * times)
        return said + "!" if exclaim else said

    @app
    def line_count(file: Path, words: list[str] | None = None, style: Literal["short", "long"] = "short") -> dict:
        lines = file.read_text().splitlines()
        return {"lines": len(lines), "words": words or [], "style": style}

    return app


def test_cli_subcommands_options_and_output(capsys, tmp_path):
    app = make_app()

    app.run(["shout", "hi", "--times", "2", "--exclaim", "--case", "lower"])
    assert capsys.readouterr().out == "hi hi!\n"

    data = tmp_path / "data.txt"
    data.write_text("a\nb\n")
    app.run(["line-count", str(data), "--words", "x", "y", "--style", "long"])
    assert '"lines": 2' in capsys.readouterr().out


def test_cli_parameter_named_command_does_not_clash_with_subcommands(capsys):
    app = make_app()

    @app
    def run_shell(command: str) -> str:
        return f"ran {command}"

    app.run(["run-shell", "ls"])
    assert capsys.readouterr().out == "ran ls\n"


def test_results_are_shown_as_json_whatever_their_shape():
    import json
    from dataclasses import dataclass
    from datetime import date

    from anyface.output import to_text

    @dataclass
    class Report:
        day: date
        case: Case
        files: tuple[Path, ...]

    def numbers():
        yield from (1, 2)

    report = Report(date(2026, 12, 8), Case.lower, (Path("a.txt"),))
    assert json.loads(to_text(report)) == {"day": "2026-12-08", "case": "lower", "files": ["a.txt"]}
    assert json.loads(to_text(numbers())) == [1, 2]


def test_cli_rejects_bad_values():
    with pytest.raises(SystemExit):
        make_app().run(["shout", "hi", "--times", "many"])


def test_web_form_runs_function_and_shows_errors():
    web = WebApp(list(make_app().specs.values()), "Tools")

    index = web.handle_get("/").body.decode()
    assert "/run/shout" in index and "/run/line_count" in index

    form = web.handle_get("/run/shout").body.decode()
    assert 'name="times"' in form and 'type="checkbox"' in form and "<option selected>upper</option>" in form

    result = web.handle_post("/run/shout", "application/x-www-form-urlencoded", b"text=hey&times=2&exclaim=on")
    assert "HEY HEY!" in result.body.decode()

    missing = web.handle_post("/run/shout", "application/x-www-form-urlencoded", b"text=&times=2")
    assert "This field is required." in missing.body.decode()

    spaced = web.handle_post("/run/shout", "application/x-www-form-urlencoded", b"text=+a++b+&case=lower")
    assert "<pre> a  b </pre>" in spaced.body.decode()


def test_web_form_remembers_an_unchecked_box():
    app = App()

    @app
    def greet(loud: bool = True) -> str:
        return f"loud={loud}"

    page = WebApp(list(app.specs.values()), "Greet").handle_post("/run/greet", "application/x-www-form-urlencoded", b"")
    assert "loud=False" in page.body.decode() and " checked" not in page.body.decode()


def test_web_form_accepts_file_uploads():
    web = WebApp(list(make_app().specs.values()), "Tools")
    boundary = "XyZ"
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="../../notes.txt"\r\n'
        "Content-Type: text/plain\r\n\r\n"
        "one\ntwo\nthree\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="words"\r\n\r\n'
        "alpha\nbeta\r\n"
        f"--{boundary}--\r\n"
    ).encode()

    response = web.handle_post("/run/line_count", f"multipart/form-data; boundary={boundary}", body)
    page = response.body.decode()
    assert "&quot;lines&quot;: 3" in page
    assert "alpha" in page and "beta" in page

    saved = [path for path in web.upload_dir.rglob("*") if path.is_file()]
    assert [path.name for path in saved] == ["notes.txt"]
    web.close()
    assert not web.upload_dir.exists()


def test_web_form_blocks_other_sites_and_foreign_hosts():
    web = WebApp(list(make_app().specs.values()), "Tools", bind_host="127.0.0.1")

    assert web.check_request("POST", {"Host": "127.0.0.1:8080", "Origin": "http://127.0.0.1:8080"}) is None
    assert web.check_request("POST", {"Host": "localhost:8080"}) is None
    assert (
        web.check_request("POST", {"Host": "127.0.0.1:8080", "Origin": "null", "Sec-Fetch-Site": "same-origin"}) is None
    )
    assert web.check_request("POST", {"Host": "127.0.0.1:8080", "Origin": "https://evil.example"}).status == 403
    assert web.check_request("POST", {"Host": "127.0.0.1:8080", "Origin": "null"}).status == 403
    assert web.check_request("POST", {"Host": "127.0.0.1:8080", "Sec-Fetch-Site": "cross-site"}).status == 403
    assert web.check_request("GET", {"Host": "evil.example:8080"}).status == 400


TOKEN = "correct-horse-battery-staple"


def test_web_form_with_a_token_asks_to_log_in():
    web = WebApp(list(make_app().specs.values()), "Tools", token=TOKEN)
    host = {"Host": "localhost:8000"}

    assert web.guard("GET", "/", host).headers == (("Location", "/login"),)
    assert web.guard("POST", "/run/shout", host).status == 401
    assert web.guard("GET", "/login", host) is None

    assert web.handle_post("/login", "application/x-www-form-urlencoded", b"token=guess").status == 401
    logged_in = web.handle_post("/login", "application/x-www-form-urlencoded", f"token={TOKEN}".encode())
    cookie = dict(logged_in.headers)["Set-Cookie"]
    assert logged_in.status == 303 and "HttpOnly" in cookie and "SameSite=Strict" in cookie and TOKEN not in cookie

    assert web.guard("GET", "/", {**host, "Cookie": cookie.split(";")[0]}) is None
    assert web.guard("POST", "/run/shout", {**host, "Authorization": f"Bearer {TOKEN}"}) is None


def test_rest_api_with_a_token_needs_a_bearer_header():
    from fastapi.testclient import TestClient

    from anyface.rest import create_api

    client = TestClient(create_api(list(make_app().specs.values()), "Tools", token=TOKEN), base_url="http://localhost")

    assert client.post("/shout", json={"text": "hi"}).status_code == 401
    assert client.post("/shout", json={"text": "hi"}, headers={"Authorization": "Bearer nope"}).status_code == 401
    allowed = client.post("/shout", json={"text": "hi"}, headers={"Authorization": f"Bearer {TOKEN}"})
    assert allowed.json() == {"result": "HI"}
    assert "HTTPBearer" in client.get("/openapi.json").json()["components"]["securitySchemes"]


def test_short_or_missing_tokens_are_refused(monkeypatch):
    from anyface.security import read_token

    monkeypatch.setenv("ANYFACE_TOKEN", "short")
    with pytest.raises(SystemExit, match="at least 16"):
        read_token("ANYFACE_TOKEN")
    monkeypatch.delenv("ANYFACE_TOKEN")
    with pytest.raises(SystemExit, match="ANYFACE_TOKEN"):
        read_token("ANYFACE_TOKEN")


def test_rest_api_validates_and_runs():
    from fastapi.testclient import TestClient

    from anyface.rest import create_api

    client = TestClient(create_api(list(make_app().specs.values()), "Tools"), base_url="http://localhost")

    response = client.post("/shout", json={"text": "hi", "times": 3, "case": "upper"})
    assert response.json() == {"result": "HI HI HI"}
    assert client.post("/shout", json={"times": 3}).status_code == 422
    assert client.post("/shout", json={"text": "hi", "case": "sideways"}).status_code == 422
    assert client.post("/shout", json={"text": "hi"}, headers={"Host": "evil.example"}).status_code == 400
    assert client.post("/shout", content='{"text": "hi"}', headers={"Content-Type": "text/plain"}).status_code == 422


def test_mcp_server_lists_and_calls_tools():
    from anyface.mcp_server import create_mcp

    server = create_mcp(list(make_app().specs.values()), "Tools")

    tools = {tool.name: tool for tool in asyncio.run(server.list_tools())}
    shout = tools["shout"]
    schema = shout.input_schema if hasattr(shout, "input_schema") else shout.inputSchema  # MCP SDK 2.x vs 1.x
    assert schema["required"] == ["text"]
    assert schema["properties"]["text"]["description"] == "What to say."

    result = asyncio.run(server.call_tool("shout", {"text": "hi", "exclaim": True}))
    assert "HI!" in str(result)
