# Development

The project uses [uv](https://docs.astral.sh/uv/) for dependency management and build tooling, so install `uv` if you don't have it. You can find their installation instructions [here](https://docs.astral.sh/uv/getting-started/installation/).

## Clone and set up

```bash
git clone https://github.com/zwood16/py_l5x.git
cd py_l5x

# Create a virtual environment and install dev dependencies
uv sync
```

`uv sync` reads `pyproject.toml`, creates `.venv/` in the project root, and installs the package in editable mode along with the `dev` dependency group (pytest, ruff, etc.).

## Run the tests

```bash
uv run pytest
```

## Build a wheel

```bash
uv build
```

This produces a `.whl` and a `.tar.gz` under `dist/`. Just to be safe, delete the `dist` folder before building a new release so that old versions aren't released alongside the new `.whl` file.

The wheel can be installed in any Python environment:

```bash
uv add /path/to/this/repo/dist/py_l5x-x.x.x-py3-none-any.whl
```

## Lint

The project uses [Ruff](https://docs.astral.sh/ruff/) for linting and import sorting (configured in `pyproject.toml`):

```bash
uv run ruff check .
uv run ruff check --fix .   # auto-fix where possible
```

## Documentation

This documentation is built with [Zensical](https://zensical.org/docs/). The configuration is in `zensical.toml`, and the pages are in `docs/`. The API reference is generated from the docstrings by [mkdocstrings](https://mkdocstrings.github.io/python/) (through Zensical's built-in `api-autonav` support), so it needs no hand-written pages: keep the Google-style docstrings up to date and the reference follows.

```bash
uv run zensical serve           # live preview at http://localhost:8000
uv run zensical build --clean   # build the static site into site/
```

The `Documentation` GitHub Actions workflow (`.github/workflows/docs.yml`) builds the site and deploys it to GitHub Pages on every push to `main`.

Zensical's own guides cover the authoring features available on these pages (for example [admonitions](https://zensical.org/docs/authoring/admonitions/) and [code blocks](https://zensical.org/docs/authoring/code-blocks/)), as well as [previewing](https://zensical.org/docs/usage/preview/) and [building](https://zensical.org/docs/usage/build/) the site.

## Studio 5000 import format

[L5X import format](import-format.md) records what Studio 5000 actually accepts when importing generated L5X files, as verified through the Logix Designer SDK. You can use this as a reference when changing any code that emits XML in the L5X format.
