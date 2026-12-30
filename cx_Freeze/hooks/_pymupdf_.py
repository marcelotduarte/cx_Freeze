"""Hooks triggered by finder when pymupdf package is included."""

from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING

from cx_Freeze.module import Module, ModuleHook

if TYPE_CHECKING:
    from cx_Freeze.finder import ModuleFinder


__all__ = ["Hook"]


class Hook(ModuleHook):
    """The Hook class for pymupdf.

    Tested pymupdf versions of pypi from 1.24.4 to 2.3
    """

    def pymupdf(self, finder: ModuleFinder, module: Module) -> None:
        """Include hidden modules of pymupdf."""
        module.in_file_system = 1  # ignore zip_include_packages
        module.ignore_names |= {
            "fontTools.subset",
            "mupdf_cppyy",
            "pymupdf_fonts",
            "PIL",
        }
        finder.exclude_module("pymupdf.mupdf-devel")
        with suppress(ImportError):
            finder.include_module("pymupdf.mupdf")
        with suppress(ImportError):
            finder.include_module("mupdf")  # conda-forge
        finder.include_module("pymupdf.table")
        finder.include_module("pymupdf.utils")
        with suppress(ImportError):
            finder.include_module("pymupdf._wxcolors")  # 1.25.4+

    def pymupdf_extra(self, _finder: ModuleFinder, module: Module) -> None:
        """Ignore development import."""
        module.ignore_names.add("_extra")

    def pymupdf_table(self, _finder: ModuleFinder, module: Module) -> None:
        """Ignore optional package."""
        module.ignore_names.add("pandas")

    def pymupdf_unified_field_model(
        self, _finder: ModuleFinder, module: Module
    ) -> None:
        """Ignore optional package."""
        module.ignore_names.add("pandas")

    def pymupdf_utils(self, _finder: ModuleFinder, module: Module) -> None:
        """Ignore development import and optional package."""
        module.ignore_names.add("fontTools.subset")
