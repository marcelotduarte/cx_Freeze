# Contributing to cx_Freeze

Thank you for wanting to improve cx_Freeze! This guide will help you get started.

## How to contribute

1. **Fork the repository** on GitHub.
2. **Clone your fork** locally:

   ```bash
   git clone https://github.com/TU-USUARIO/cx_Freeze.git
   cd cx_Freeze
   ```

3. **Create a branch** for your change:

   ```bash
   git checkout -b feature/your-change-name
   ```

4. **Install development dependencies**:

   ```bash
   uv pip install --upgrade -r pyproject.toml --group tests --group dev --group doc
   pre-commit install
   ```

5. **Make your changes** and test them:

   ```bash
   # Run tests
   uv run --no-project coverage run -m pytest --dist=loadfile -nauto tests

   # Run linting
   ruff check cx_Freeze tests
   ruff format --check cx_Freeze tests

   # Run type checking
   uv run --no-project ty --no-sync
   ```

6. **Commit your changes** with a clear message:

   ```bash
   git add .
   git commit -m "Describe what you changed and why"
   ```

7. **Push to your fork**:

   ```bash
   git push origin feature/your-change-name
   ```

8. **Open a Pull Request** on the original repository.

## Areas where help is needed

- **Documentation:** Examples, docstrings, and the user guide can always be improved.
- **Tests:** More test coverage for edge cases and platform-specific behavior.
- **Bug fixes:** Check the [open issues](https://github.com/marcelotduarte/cx_Freeze/issues) for bugs labeled `good first issue` or `help wanted`.
- **Windows-specific improvements:** cx_Freeze supports Windows installers (MSI), shortcuts, and manifest generation.
- **macOS-specific improvements:** DMG generation, app bundles, and code signing.

## Code style

- Follow PEP 8.
- Line length: 79 characters.
- Run `ruff check cx_Freeze tests` before submitting.
- Run `ruff format cx_Freeze tests` to format code.
- Run `uv run --no-project ty --no-sync` for type checking.
- Pre-commit hooks must pass (ruff, black, ty, codespell, prettier, zizmor, shellcheck).

## Reporting issues

When opening an issue, please include:

- Your operating system and Python version.
- The cx_Freeze version (`cxfreeze --version`).
- Your `setup.py` or `pyproject.toml` configuration (if relevant).
- The full error message or traceback.
- A minimal reproducible example if possible.

## License

By contributing, you agree that your contributions will be licensed under the PSF-2.0 License.
