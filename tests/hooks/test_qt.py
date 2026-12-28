"""Tests for hooks for qt."""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING, cast

import pytest
from _pytest.outcomes import Failed
from packaging.requirements import Requirement

from cx_Freeze._compat import (
    ABI_THREAD,
    IS_ARM_64,
    IS_CONDA,
    IS_LINUX,
    IS_MACOS,
    IS_MINGW,
    IS_WINDOWS,
)

if TYPE_CHECKING:
    from pathlib import Path

    from tests.conftest import TempPackage

TIMEOUT = 15

SOURCE_QT = """
test_qt.py
    from %(qt_mod)s.QtCore import QTimer
    from %(qt_mod)s.QtWidgets import QApplication, QLabel

    app = QApplication([])
    label = QLabel("Hello from Qt!")
    label.show()
    timer = QTimer()

    def quit():
        print(label.text())
        app.quit()

    timer.start(500)
    timer.timeout.connect(quit)
    if hasattr(app, "exec"):
        app.exec()
    else:
        app.exec_()

pyproject.toml
    [project]
    name = "test_qt"
    version = "0.1.2.3"
    dependencies = ["%(qt_requirement)s"]

    [tool.cxfreeze]
    executables = ["test_qt.py"]

    [tool.cxfreeze.build_exe]
    include-msvcr = true
    excludes = ["tkinter"]
    silent = true
"""


def find_duplicates_libs(build_lib_dir: Path) -> dict[str, list[str]]:
    """Look for any duplicate libs files in the build lib dir."""
    if IS_MINGW or IS_WINDOWS:
        extension = "*.dll"
    elif IS_MACOS:
        extension = "*.dylib"
    else:
        extension = "*.so*"
    libs = {}
    for p in build_lib_dir.glob(f"**/{extension}"):
        if p.name not in libs:
            libs[p.name] = []
        libs[p.name].append(str(p.relative_to(build_lib_dir)))
    return {k: v for k, v in libs.items() if len(v) > 1}


def skip_unsupported(qt_impl: str) -> str | None:
    """Skip if the Qt variant is not supported in the test system."""
    msg = None
    if IS_CONDA:
        if qt_impl == "PyQt5" and sys.version_info[:2] >= (3, 15):
            msg = "PyQt5 does not support Python 3.15 on conda-forge"
        elif qt_impl == "PyQt6" and sys.version_info[:2] >= (3, 15):
            msg = "PyQt6 does not support Python 3.15 on conda-forge"
        elif qt_impl == "PySide2" and sys.version_info[:2] >= (3, 13):
            msg = "PySide2 does not support Python 3.13+ on conda-forge"
    elif qt_impl == "PySide2":
        if IS_MACOS:
            msg = "PySide2 does not support macOS"
        elif not IS_MINGW and sys.version_info[:2] >= (3, 11):
            msg = "PySide2 does not support Python 3.11+"
    elif qt_impl in ("PyQt5", "PyQt6") and sys.version_info[:2] >= (3, 15):
        msg = f"{qt_impl} does not support Python 3.15+"
    elif (
        qt_impl in ("PyQt5", "PySide2")
        and (IS_LINUX or IS_WINDOWS)
        and IS_ARM_64
    ):
        msg = f"{qt_impl} not supported in arm64"
    elif qt_impl in ("PyQt6", "PySide6") and IS_LINUX:
        from platform import libc_ver  # noqa: PLC0415

        version_raw = libc_ver()
        version = tuple(map(int, version_raw[1].split(".")))
        if version < (2, 28):
            return (
                f"{qt_impl} requires glibc>=2.28, "
                f"found {version_raw[0]} {version_raw[1]}"
            )
    return msg


@pytest.mark.xfail(
    ABI_THREAD == "t",
    raises=ModuleNotFoundError,
    reason="Qt does not support Python 3.14t/3.15t",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.venv
@pytest.mark.parametrize(
    "qt_requirement", ["PyQt5", "PyQt6", "PySide2", "PySide6"]
)
def test_qt(tmp_package: TempPackage, qt_requirement: str) -> None:
    """Test if qt is working correctly."""
    req = Requirement(qt_requirement)
    qt_mod = req.name

    msg = skip_unsupported(qt_mod)
    if msg is not None:
        pytest.skip(msg)

    tmp_package.map_package_to_conda |= {
        "PyQt5": "pyqt",  # 5.15.11
        "PyQt6": "pyqt6",  # 6.12.0
        "PySide2": "pyside2",  # 5.15.15
        "PySide6": "pyside6",  # 6.11.3
    }
    tmp_package.map_package_to_mingw |= {
        "PyQt5": "python-pyqt5",
        "PyQt6": "python-pyqt6",
        "PySide2": "pyside2",
        "PySide6": "pyside6",
    }

    # Freeze the app and check if it is created
    tmp_package.create(
        SOURCE_QT % {"qt_mod": qt_mod, "qt_requirement": qt_requirement}
    )
    result_freeze = tmp_package.freeze()
    try:
        missing = cast(
            "list[str]",
            result_freeze.stdout.get_lines_after("Missing dependencies:"),
        )
    except ValueError:
        missing = None
    else:
        for i, m in enumerate(missing):
            missing[i] = m.replace("? ", "")
        missing.pop()
        missing.pop()
    executable = tmp_package.executable("test_qt")
    assert executable.is_file()

    # Check for duplicate libs
    duplicate_libs = find_duplicates_libs(executable.parent / "lib")
    assert not duplicate_libs

    # Should pass at least one test on Linux
    expected = "Hello from Qt!"
    failed = 0
    failed_msg = ""

    # test with the default platform plugin
    result = tmp_package.run(executable, timeout=TIMEOUT)
    try:
        result.stdout.fnmatch_lines(expected)
    except Failed as exc:
        failed += 1
        failed_msg = str(exc)

    # test with offscreen platform plugin
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = "offscreen"
    offscreen = tmp_package.run(executable, timeout=TIMEOUT, env=env)
    try:
        offscreen.stdout.fnmatch_lines(expected)
    except Failed as exc:
        failed += 1
        failed_msg = str(exc)

    if IS_LINUX:
        if failed > 1:
            # xfail in the CI or containers, because of missing xcb libs
            if result.ret != 0 and offscreen.ret != 0 and missing:
                pytest.xfail("Missing dependencies: " + ", ".join(missing))
            pytest.fail(failed_msg)
    elif failed != 0:
        pytest.fail(failed_msg)
