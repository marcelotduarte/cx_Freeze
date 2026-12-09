"""Hooks triggered by finder when rasterio package is included."""

from __future__ import annotations

import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from textwrap import dedent
from typing import TYPE_CHECKING

from cx_Freeze._compat import IS_CONDA, IS_MACOS, IS_WINDOWS
from cx_Freeze.module import ModuleHook

if TYPE_CHECKING:
    from cx_Freeze.finder import ModuleFinder
    from cx_Freeze.module import Module

__all__ = ["Hook"]


class Hook(ModuleHook):
    """The Hook class for rasterio.

    Tested rasterio versions of pypi from 1.3.0 to 1.5.2
    """

    def rasterio(self, finder: ModuleFinder, module: Module) -> None:
        """Load rasterio as a package.

        The rasterio package loads items within itself in a way that causes
        problems without libs and data being present.
        """
        if module.in_file_system == 0 and IS_MACOS and not IS_CONDA:
            # rasterio fails in macOS using zipfile
            module.in_file_system = 1
        # TODO: this can be optimized w/ finder.exclude_module("rasterio.rio")?
        finder.include_package("rasterio")

        dist = module.root.distribution
        if dist is None:
            return
        if dist.installer == "conda":
            if IS_WINDOWS:
                gdal_data = Path(sys.base_prefix, "Library", "share", "gdal")
                proj_data = Path(sys.base_prefix, "Library", "share", "proj")
            else:
                gdal_data = Path(sys.base_prefix, "share", "gdal")
                proj_data = Path(sys.base_prefix, "share", "proj")
        elif module.in_file_system == 0 and module.file:
            gdal_data = module.file.parent / "gdal_data"
            proj_data = module.file.parent / "proj_data"
        else:
            gdal_data = None
            proj_data = None

        if gdal_data and proj_data:
            if gdal_data.is_dir():
                finder.include_files(
                    gdal_data, "share/gdal", copy_dependent_files=False
                )
            if proj_data.is_dir():
                finder.include_files(
                    proj_data, "share/proj", copy_dependent_files=False
                )
            patch = r"""
                # cx_Freeze patch start
                import os as _os
                import sys as _sys

                _prefix = _os.path.normpath(_sys.prefix)
                _os.environ.setdefault(
                    "GDAL_DATA", _os.path.join(_prefix, "share", "gdal")
                )
                # cx_Freeze patch end
            """
            loader = module.loader
            if not isinstance(loader, SourceFileLoader):
                return
            source_code = loader.get_source(module.name)
            if source_code is None:
                return
            module.code = loader.source_to_code(
                dedent(patch) + source_code,
                loader.get_filename(module.name),
                _optimize=finder.optimize,
            )

    def rasterio_plot(self, _finder: ModuleFinder, module: Module) -> None:
        module.ignore_names.add("matplotlib.pyplot")

    def rasterio_rio_insp(self, _finder: ModuleFinder, module: Module) -> None:
        module.ignore_names |= {"IPython", "matplotlib.pyplot"}

    def rasterio_session(self, _finder: ModuleFinder, module: Module) -> None:
        module.ignore_names |= {"boto3", "swiftclient.client"}

    def rasterio__show_versions(
        self, finder: ModuleFinder, module: Module
    ) -> None:
        dist = module.root.distribution
        version = tuple(map(int, dist.version[:3])) if dist else (0, 0, 0)
        if version != (1, 5, 0):
            return
        # Fix for rasterio 1.5.0 only
        loader = module.loader
        if not isinstance(loader, SourceFileLoader):
            return
        source_code = loader.get_source(module.name)
        if source_code is None:
            return
        source_code = source_code.replace(
            "import importlib",
            "import importlib.metadata  # cx_Freeze patch # ",
        )
        module.code = loader.source_to_code(
            source_code,
            loader.get_filename(module.name),
            _optimize=finder.optimize,
        )

    def rasterio__io(
        self,
        finder: ModuleFinder,
        module: Module,  # noqa: ARG002
    ) -> None:
        finder.include_module("rasterio.sample")
        finder.include_module("rasterio.vrt")

    def rasterio__warp(
        self,
        finder: ModuleFinder,
        module: Module,  # noqa: ARG002
    ) -> None:
        finder.include_module("rasterio._features")
