# anyface

**Write a Python function once. Get a CLI, a web form, a REST API and an MCP tool.**

![anyface demo: one function becomes a CLI, a web form, a REST API and an MCP tool](docs/demo.gif)

anyface reads your function's type hints, defaults and help text, and builds every interface from them. You don't write any UI or routing code, and the argument definitions can't drift apart between interfaces.

```python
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

```text
python app.py photo.jpg --width 400 --grayscale   # command line
python app.py --web                               # web form in the browser
python app.py --api                               # REST API with OpenAPI docs at /docs
python app.py --mcp                               # MCP server for Claude, Cursor and other AI tools
```

## Install

```text
pip install anyface             # CLI and web form, no dependencies
pip install "anyface[api]"      # adds the REST API (FastAPI + Uvicorn)
pip install "anyface[mcp]"      # adds the MCP server
pip install "anyface[all]"      # everything
```

Requires Python 3.10 or newer.

## The four interfaces

| Run with | You get |
|---|---|
| *(nothing)* | A command-line tool. Required parameters are positional and the rest are `--options`. With several functions, each becomes a subcommand. |
| `--web` | A web form for people who don't use a terminal. `Path` parameters become file uploads, and a returned file can be downloaded, with images shown inline. |
| `--api` | A REST API: `POST /<function>` with a JSON body, plus interactive docs at `/docs`. |
| `--mcp` | An MCP server over stdio, so AI assistants can call your function as a tool. |

`--web` and `--api` also accept `--host` and `--port` (the default is `127.0.0.1:8000`).

## Supported parameter types

| Type hint | CLI | Web form |
|---|---|---|
| `str`, `int`, `float` | value | text or number box |
| `bool` | `--flag` / `--no-flag` | checkbox |
| `Path` | file path | file upload |
| `Literal["a", "b"]` or an `Enum` | one of the choices | dropdown |
| `list[str]`, `list[int]`, `list[float]`, `list[Path]` | several values | one item per line |
| `X \| None` | optional | optional |

Parameters without a type hint are treated as `str`, or take the type of their default value.

## Help text

Add help text with `Annotated`:

```python
def resize(width: Annotated[int, "New width in pixels."] = 800): ...
```

or with a Google- or NumPy-style docstring. The first paragraph of the docstring becomes the function's description, and the `Args:` section gives the help for each parameter.

## Several functions

Decorate as many functions as you like in one file:

```text
python text_tools.py word-count "the quick brown fox"
python text_tools.py slugify "Hello World" --separator _
python text_tools.py --web        # a start page that links to each function
```

See the [`examples/`](examples) folder for runnable demos.

## Using it from code

`anyface` is a ready-made `App`. Create your own when you want a separate set of functions or a custom title:

```python
from anyface import App

app = App(title="Image tools")

@app
def resize(...): ...

app.run(["--web", "--port", "9000"])
```

The decorator returns your function unchanged, so you can still call it normally.

## What anyface does not do (yet)

- **Authentication or deployment.** The servers are meant for local use and trusted networks. Put them behind your own proxy if you need more.
- **Custom page layouts.** If you need a designed app, Gradio or Streamlit are better choices.
- **Background jobs or progress bars.** Each call returns its result directly.
- **Pydantic models as parameters.** These are planned.

## License

MIT
