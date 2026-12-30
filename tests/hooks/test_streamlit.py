"""Tests for hooks of streamlit."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

from cx_Freeze._compat import IS_ARM_64, IS_CONDA, IS_MINGW, IS_WINDOWS

if TYPE_CHECKING:
    from tests.conftest import TempPackage

TIMEOUT = 15 * (2 if IS_CONDA else 1)

SOURCE_TEST = """
test_streamlit.py
    import sys
    import streamlit

    streamlit.header("Hello from cx_Freeze")
    streamlit.write(f"streamlit version {streamlit.__version__}")
pyproject.toml
    [project]
    name = "test_streamlit"
    version = "0.1.2.3"
    dependencies = [
        "streamlit>=1.51",
    ]

    [[tool.cxfreeze.executables]]
    script = "test_streamlit.py"
    init_script = "streamlit"

    [tool.cxfreeze.build_exe]
    include-msvcr = true
    excludes = ["tkinter"]
    silent = true
"""


@pytest.mark.xfail(
    IS_MINGW,
    raises=ModuleNotFoundError,
    reason="streamlit not supported in mingw",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.xfail(
    IS_WINDOWS and IS_ARM_64,
    raises=ModuleNotFoundError,
    reason="streamlit does not support Windows arm64",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.venv
def test_streamlit(tmp_package: TempPackage) -> None:
    """Test if streamlit hook is working correctly.

    No additional test is needed, as the hook ignores zip_include_packages.
    """
    tmp_package.create(SOURCE_TEST)
    tmp_package.freeze()

    executable = tmp_package.executable("test_streamlit")
    assert executable.is_file()
    result = tmp_package.run(
        [
            executable,
            "--server.showEmailPrompt=false",
            "--browser.gatherUsageStats=false",
        ],
        timeout=TIMEOUT,
        raise_on_timeout=False,
    )
    result.stdout.fnmatch_lines(
        ["*You can now view your Streamlit app in your browser."]
    )
