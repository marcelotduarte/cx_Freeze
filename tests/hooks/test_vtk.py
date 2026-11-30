"""Tests for hooks of numpy and packages that depend on it.

I.e. also tests matplotlib, scipy, shapely, and vtk.
"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

import pytest

from cx_Freeze._compat import (
    ABI_THREAD,
    IS_ARM_64,
    IS_CONDA,
    IS_LINUX,
    IS_MACOS,
    IS_WINDOWS,
    IS_X86_64,
)

if TYPE_CHECKING:
    from tests.conftest import TempPackage

TIMEOUT = 15 * (2 if IS_CONDA else 1) * (2 if IS_MACOS else 1)
TIMEOUT_SLOW = 30 * (2 if IS_CONDA else 1) * (2 if IS_MACOS else 1)
TIMEOUT_VERY_SLOW = 90 * (2 if IS_CONDA else 1) * (2 if IS_MACOS else 1)

zip_packages = pytest.mark.parametrize(
    "zip_packages", [False, True], ids=["", "zip_packages"]
)

SOURCE_TEST_VTK = """
test_vtk.py
    import numpy as np
    import vtkmodules
    from vtkmodules.vtkCommonMath import vtkMatrix3x3

    def main():
        shape = (3, 3)
        m = vtkMatrix3x3()
        m.SetElement(2, 1, 2.0)  # Set element (2,1) to 2.0
        print('Original matrix:')
        print_matrix(m.GetData(), shape)
        m.Invert()
        print('Inverse:')
        print_matrix(m.GetData(), shape)

    def print_matrix(m, shape):
        data = np.array(m)
        data = data.reshape(shape)
        print(data)

    if __name__ == '__main__':
        print("Hello from cx_Freeze")
        print("numpy version", np.__version__)
        print("vtkmodules version", vtkmodules.__version__)
        main()
pyproject.toml
    [project]
    name = "test_vtk"
    version = "0.1.2.3"
    dependencies = ["vtk"]

    [tool.cxfreeze]
    executables = ["test_vtk.py"]

    [tool.cxfreeze.build_exe]
    include-msvcr = true
    excludes = ["tkinter", "PySide6", "shiboken6"]
    silent = true
"""
IS_CONDA_WINDOWS_X64 = IS_CONDA and IS_WINDOWS and IS_X86_64
IS_CONDA_MACOS_ARM64 = IS_CONDA and IS_MACOS and IS_ARM_64

IS_LINUX_ARM64 = IS_LINUX and IS_ARM_64
IS_LINUX_X64 = IS_LINUX and IS_X86_64

IS_MACOS_ARM64 = IS_MACOS and IS_ARM_64
IS_MACOS_X64 = IS_MACOS and IS_X86_64

IS_WINDOWS_ARM64 = IS_WINDOWS and IS_ARM_64
IS_WINDOWS_X64 = IS_WINDOWS and IS_X86_64


@pytest.mark.skipif(
    IS_CONDA_WINDOWS_X64 or IS_CONDA_MACOS_ARM64,
    reason="vtkmodules (vtk) is too slow in conda-forge",
)
@pytest.mark.xfail(
    IS_WINDOWS_ARM64,
    raises=ModuleNotFoundError,
    reason="vtkmodules (vtk) does not support Windows arm64",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.xfail(  # 3.15 only on Linux, macOS and Windows x64
    sys.version_info[:2] >= (3, 15)
    and not (
        IS_LINUX_ARM64
        or IS_LINUX_X64
        or IS_MACOS_ARM64
        or IS_MACOS_X64
        or IS_WINDOWS_X64
    ),
    raises=ModuleNotFoundError,
    reason="vtkmodules (vtk) does not support Python 3.15 on this platform",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.xfail(  # 3.14t only on Linux, macOS x64 and Windows x64
    sys.version_info[:2] == (3, 14)
    and ABI_THREAD == "t"
    and not (IS_LINUX_ARM64 or IS_LINUX_X64 or IS_MACOS_X64 or IS_WINDOWS_X64),
    raises=ModuleNotFoundError,
    reason="vtkmodules (vtk) does not support Python 3.14t in this platform",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.xfail(  # 3.15t only on Linux and macOS x64
    sys.version_info[:2] == (3, 15)
    and ABI_THREAD == "t"
    and not (IS_LINUX_ARM64 or IS_LINUX_X64 or IS_MACOS_X64),
    raises=ModuleNotFoundError,
    reason="vtkmodules (vtk) does not support Python 3.15t in this platform",
    strict=not bool(int(os.getenv("PYTEST_LAX_XFAIL", "0"))),
)
@pytest.mark.venv
@zip_packages
def test_vtk(tmp_package: TempPackage, zip_packages: bool) -> None:
    """Test if vtkmodules hook is working correctly."""
    tmp_package.map_package_to_mingw["vtk"] = "vtk"

    tmp_package.create(SOURCE_TEST_VTK)
    if zip_packages:
        pyproject = tmp_package.path / "pyproject.toml"
        buf = pyproject.read_bytes().decode().splitlines()
        buf += ['zip_include_packages = "*"', 'zip_exclude_packages = ""']
        pyproject.write_bytes("\n".join(buf).encode("utf_8"))
    tmp_package.freeze()

    executable = tmp_package.executable("test_vtk")
    assert executable.is_file()
    result = tmp_package.run(executable, timeout=TIMEOUT)
    result.stdout.fnmatch_lines(
        [
            "Hello from cx_Freeze",
            "numpy version *",
            "vtkmodules version *",
            "Original matrix:",
            "Inverse:",
        ]
    )
