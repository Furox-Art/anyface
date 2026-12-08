# Contributing to anyface

Thanks for helping! Bug reports, ideas and pull requests are all welcome.

## Set up

```text
git clone https://github.com/Tejo0507/anyface
cd anyface
python -m venv .venv
.venv/bin/pip install -e ".[dev]"        # Windows: .venv\Scripts\pip install -e ".[dev]"
```

## Branches and commits

Never commit straight to `main`. Make one branch per change, named after what it does:

| Prefix | Use for | Example |
|---|---|---|
| `feat/` | New behavior | `feat/pydantic-parameters` |
| `fix/` | Bug fixes | `fix/web-form-origin-check` |
| `docs/` | Documentation only | `docs/readme-plain-style` |
| `chore/` | Tooling, CI, dependencies | `chore/ci-python-3.14` |

Split the work into small commits that each make sense on their own, and write subjects in the imperative mood, such as "Add multi-file uploads to the web form". Push the branch and open a pull request. It is merged into `main` once CI passes.

## Before you open a pull request

```text
pytest -q
ruff check .
ruff format .
```

CI runs the same checks on Python 3.10 to 3.14 on Linux, and on Windows and macOS.

## Code style

- Use plain, readable names. A good name beats a comment.
- No docstrings in the library code. Add a short `#` comment only when the *why* isn't obvious.
- Keep the core dependency-free. FastAPI and the MCP SDK are optional extras, imported only inside the adapters that need them.
- Add a test only when it protects real behavior. No tests that just repeat the code.

## How the code is organized

| File | Job |
|---|---|
| `spec.py` | Reads a function's signature, type hints and help text into a `FunctionSpec` |
| `cli.py` | Builds the command line with `argparse` |
| `web.py` | The web form, using only the standard library |
| `rest.py` | The REST API, built on FastAPI |
| `mcp_server.py` | The MCP server, supporting MCP SDK 1.x and 2.x |
| `schema.py` | JSON types shared by the REST and MCP adapters |
| `security.py` | Host and origin checks, and the public-bind warning |
| `launcher.py` | The `anyface script.py:func` command |
| `app.py` | The `@anyface` decorator and `run()` |

A new interface is one new adapter that reads `FunctionSpec`. Nothing else has to change.

## Reporting security issues

Please follow [SECURITY.md](SECURITY.md) and don't open a public issue.
