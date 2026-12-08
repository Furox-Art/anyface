<div align="center">

# anyface

### Write a Python function once. Get a CLI, a web form, a REST API and an MCP tool.

[![CI](https://github.com/Tejo0507/anyface/actions/workflows/ci.yml/badge.svg)](https://github.com/Tejo0507/anyface/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%E2%80%93%203.14-3776AB?logo=python&logoColor=white)
![Core dependencies](https://img.shields.io/badge/core%20dependencies-0-brightgreen)
![MCP](https://img.shields.io/badge/MCP-ready-7B93FF)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[Quick start](#-quick-start) ·
[No-code mode](#-no-code-mode) ·
[Interfaces](#-four-interfaces-one-source-of-truth) ·
[Types](#-supported-types) ·
[Security](#-secure-by-default) ·
[FAQ](#-faq)

<br>

![anyface demo: one function becomes a CLI, a web form, a REST API and an MCP tool](docs/demo.gif)

</div>

---

anyface reads your function's **type hints, defaults and help text**, and builds every interface from them. You don't write UI code, routes, argument parsers or tool schemas, and the four interfaces can never drift apart, because they all come from one source of truth: your function.

## ✨ Why anyface

- **🪄 One decorator, four interfaces.** A command line, a browser form, a REST API with OpenAPI docs, and an MCP tool for AI assistants.
- **🧑‍🤝‍🧑 Share with people who don't code.** `--web` gives a colleague a clean form with file uploads, image previews and downloads.
- **🤖 Ready for AI tools.** `--mcp` lets Claude, Cursor and any other MCP client call your function, with a proper schema.
- **🪶 Zero dependencies at its core.** The CLI and the web form use only the standard library. FastAPI and the MCP SDK are optional extras.
- **🔒 Secure by default.** Localhost only, with DNS-rebinding and cross-site protection built in. [More below](#-secure-by-default).
- **🧩 No lock-in.** The decorator returns your function unchanged, so it stays a normal Python function you can import, test and call.

## 🚀 Quick start

```bash
pip install "anyface[all]"
```

```python
# app.py
from pathlib import Path
from typing import Annotated

from anyface import anyface


@anyface
def resize(
    image: Annotated[Path, "The picture to resize."],
    width: Annotated[int, "New width in pixels."] = 800,
    grayscale: bool = False,
) -> Path:
    ...


if __name__ == "__main__":
    anyface.run()
```

```bash
python app.py photo.jpg --width 400 --grayscale   # 💻 command line
python app.py --web                               # 🌐 web form in the browser
python app.py --api                               # 🔌 REST API with docs at /docs
python app.py --mcp                               # 🤖 MCP server for AI assistants
```

That's all. There's nothing else to configure.

## 🪄 No-code mode

Already have a script? You don't need to change it. Point the `anyface` command at the file:

```bash
anyface tools.py --web                     # every public function in tools.py
anyface tools.py:resize photo.jpg          # just one function, on the command line
anyface tools.py:resize,crop --api         # a few functions
anyface mypackage.images:resize --mcp      # a function from an installed module
```

Functions anyface can't serve yet, like ones taking a `dict`, are skipped with a short note.

## 🧭 Four interfaces, one source of truth

| Run with | You get |
|---|---|
| 💻 *(nothing)* | A **command line**. Required parameters are positional and the rest are `--options`. Booleans become `--flag` / `--no-flag`. Several functions become subcommands. |
| 🌐 `--web` | A **web form** for people. `Path` becomes a file upload, choices become dropdowns, returned images show inline, and returned files can be downloaded. It has light and dark themes. |
| 🔌 `--api` | A **REST API**: `POST /<function>` with a JSON body, validation errors returned as `422`, and interactive docs at `/docs`. |
| 🤖 `--mcp` | An **MCP server** over stdio, with a JSON schema built from your type hints and help text. It works with MCP SDK 1.x and 2.x. |

`--web` and `--api` also take `--host` and `--port`. The default is `127.0.0.1:8000`.

<details>
<summary><b>🤖 Connect it to Claude Desktop</b></summary>

<br>

Add this to `claude_desktop_config.json`, using absolute paths:

```json
{
  "mcpServers": {
    "image-tools": {
      "command": "python",
      "args": ["/path/to/app.py", "--mcp"]
    }
  }
}
```

Or skip editing the script and use the no-code command:

```json
{
  "mcpServers": {
    "image-tools": {
      "command": "anyface",
      "args": ["/path/to/tools.py", "--mcp"]
    }
  }
}
```

</details>

<details>
<summary><b>🔌 Call the REST API</b></summary>

<br>

```bash
curl -X POST http://127.0.0.1:8000/resize \
     -H "Content-Type: application/json" \
     -d '{"image": "photo.jpg", "width": 400}'
# {"result": "photo-400px.jpg"}
```

</details>

## 🧱 Supported types

| Type hint | 💻 CLI | 🌐 Web form | 🔌 API / 🤖 MCP |
|---|---|---|---|
| `str`, `int`, `float` | value | text or number box | string / integer / number |
| `bool` | `--flag` / `--no-flag` | checkbox | boolean |
| `Path` | file path | file upload | string path |
| `Literal["a", "b"]` or an `Enum` | one of the choices | dropdown | enum |
| `list[str \| int \| float]` | several values | one item per line | array |
| `list[Path]` | several paths | multi-file upload | array of paths |
| `X \| None` / `Optional[X]` | optional | optional | nullable |
| `async def` | ✅ | ✅ | ✅ |

Parameters without a type hint are treated as `str`, or take the type of their default value.

## 📝 Help text

Write help text with `Annotated`:

```python
def resize(width: Annotated[int, "New width in pixels."] = 800): ...
```

Or keep using the docstrings you already have. Google and NumPy styles both work. The first paragraph becomes the function's description, and the `Args:` or `Parameters` section gives each parameter its help text.

## 🧰 Several functions

Decorate as many functions as you like:

```bash
python text_tools.py word-count "the quick brown fox"
python text_tools.py slugify "Hello World" --separator _
python text_tools.py --web     # a start page that links to each function
```

The [`examples/`](examples) folder has runnable demos: image resizing, CSV summaries and text tools.

## 🧑‍💻 Use it from code

`anyface` is a ready-made `App`. Create your own when you want a separate set of functions or a custom title:

```python
from anyface import App

app = App(title="Image tools")

@app
def resize(...): ...

app.run(["--web", "--port", "9000"])
```

## 🔒 Secure by default

anyface is built for running **your own functions on your own machine**, and the defaults reflect that:

| Protection | What it stops |
|---|---|
| Listens on `127.0.0.1` only | Other machines on your network reaching your functions |
| Rejects foreign `Host` headers | **DNS rebinding**, where a malicious site points its domain at your localhost |
| Same-origin check on form posts | **Cross-site request forgery** from other websites |
| JSON-only REST API | HTML forms on other sites calling your API |
| Private, cleaned-up upload folder | Uploads escaping their folder, or leftover files after the server stops |
| 200 MB request limit | One request filling your memory |
| Attachment-only downloads, strict CSP, `nosniff`, `DENY` framing | Returned HTML or SVG files running scripts, and clickjacking |
| Escaped output, unguessable download tokens | Script injection, and guessing other people's files |

**There's no login.** If you choose `--host 0.0.0.0`, anyone who can reach your machine can run your functions, and anyface prints a warning when you do. The full details and how to report a vulnerability are in [SECURITY.md](SECURITY.md).

## ⚖️ How it compares

| | 💻 CLI | 🌐 Web form | 🔌 REST | 🤖 MCP | From plain type hints | Core dependencies |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| **anyface** | ✅ | ✅ | ✅ | ✅ | ✅ | **none** |
| Typer | ✅ | — | — | — | ✅ | a few |
| FastAPI | — | — | ✅ | — | ✅ | several |
| FastMCP / MCP SDK | — | — | — | ✅ | ✅ | several |
| Gradio | — | ✅ | ✅ | ✅ | you declare components | many |

Use **Gradio** or **Streamlit** when you need a custom-designed app. Use **anyface** when you want your function available everywhere, with no UI code at all.

## ❓ FAQ

<details>
<summary><b>Does my function change?</b></summary>
<br>
No. <code>@anyface</code> registers the function and returns it unchanged. You can still import it and call it directly.
</details>

<details>
<summary><b>Can I run the web form and the API at the same time?</b></summary>
<br>
Yes. Start two processes on different ports, for example <code>--web --port 8000</code> and <code>--api --port 8001</code>.
</details>

<details>
<summary><b>Port 8000 doesn't work on my Windows machine.</b></summary>
<br>
Windows sometimes reserves that port range. anyface tells you when this happens. Pick another port with <code>--port 8080</code>.
</details>

<details>
<summary><b>What happens with a parameter type anyface doesn't support?</b></summary>
<br>
You get a clear error when the function is registered, naming the parameter and its type. The no-code command skips that function with a note instead.
</details>

<details>
<summary><b>Can I deploy this publicly?</b></summary>
<br>
anyface has no authentication, so put it behind a proxy that handles login, such as an authenticating reverse proxy or a VPN. See <a href="SECURITY.md">SECURITY.md</a>.
</details>

## 🗺️ Roadmap

- [ ] Pydantic models and dataclasses as parameters
- [ ] Progress bars and long-running jobs in the web form
- [ ] Serving `--web` and `--api` from one server
- [ ] A `share` command for a temporary public link
- [ ] Optional authentication for public binds

Ideas and votes are welcome in [issues](https://github.com/Tejo0507/anyface/issues).

## 🤝 Contributing

Pull requests are welcome! [CONTRIBUTING.md](CONTRIBUTING.md) covers setup, code style and how the code is organized. Please report security problems privately, as [SECURITY.md](SECURITY.md) describes.

## 📄 License

[MIT](LICENSE) © Tejo Sridhar M V S
