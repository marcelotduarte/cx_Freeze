# cx_Freeze — Notes for AI Agents

cx_Freeze creates standalone executables from Python scripts. It is cross-platform and works on Windows, macOS, and Linux.

## Repository structure

```
cx_Freeze/
├── cx_Freeze/              # Core package
│   ├── command/            # setuptools commands (build_exe, bdist_msi, etc.)
│   ├── hooks/              # Runtime hooks for specific packages
│   ├── importshed/         # Stub .pyi files for import analysis
│   ├── cli.py              # CLI entry point (cxfreeze command)
│   ├── freezer.py          # Core freezing logic
│   ├── finder.py           # Module discovery and dependency analysis
│   ├── executable.py       # Executable configuration
│   ├── dep_parser.py       # Dependency parser
│   ├── common.py           # Shared utilities
│   └── ...
├── tests/                  # pytest tests
├── samples/                # Example applications
├── doc/                    # Sphinx documentation
├── ci/                     # CI helper scripts
├── pyproject.toml          # Project metadata
└── .pre-commit-config.yaml # Pre-commit hooks
```

## Key files

- `cx_Freeze/freezer.py` — Core `Freezer` class that builds executables.
- `cx_Freeze/finder.py` — `ModuleFinder` for dependency discovery.
- `cx_Freeze/cli.py` — `cxfreeze` CLI entry point.
- `cx_Freeze/common.py` — Shared utility functions (`normalize_to_list`, `process_path_specs`, etc.).
- `cx_Freeze/exception.py` — Custom exceptions (`OptionError`, etc.).
- `tests/conftest.py` — pytest fixtures and configuration.

## How to run tests

```bash
# Install dependencies
uv pip install --upgrade -r pyproject.toml --group tests

# Run all tests
uv run --no-project coverage run -m pytest --dist=loadfile -nauto tests

# Run a specific test file
uv run --no-project coverage run -m pytest tests/test_freezer.py

# Run with linting
ruff check cx_Freeze tests
ruff format --check cx_Freeze tests
```

## Type checking

```bash
uv run --no-project ty --no-sync
```

## Pre-commit

The project uses pre-commit with ruff, black, ty, codespell, prettier, zizmor, and shellcheck.

```bash
pre-commit install
pre-commit run --all-files
```

## Notes for AI agents

- cx_Freeze supports Python 3.11–3.15 (`requires-python = ">=3.11,<3.16"` in pyproject.toml).
- The project uses `setuptools` as build backend with `setuptools>=84.0,<85.0`.
- Windows-specific code is in `cx_Freeze/command/bdist_msi.py` and `cx_Freeze/winversioninfo.py`.
- macOS-specific code is in `cx_Freeze/darwintools.py`.
- Linux-specific code uses `patchelf` for ELF manipulation.
- Pre-commit hooks must pass before a PR is reviewed.
- Type checking with `ty` is part of CI.
- Tests use `pytest-xdist` for parallel execution (`-nauto`).
- Coverage is measured with `coverage` and reported via `python-coverage-comment-action`.
